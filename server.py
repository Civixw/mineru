import json
import tempfile
import os
import shutil
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse

app = FastAPI(title="MinerU Document Parser")

SUPPORTED_SUFFIXES = {".pdf", ".docx", ".pptx", ".xlsx", ".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"}


def block_to_markdown(block):
    """将单个 block 转换为 markdown 文本"""
    block_type = block.get("type", "text")
    level = block.get("level", 0)

    texts = []
    for line in block.get("lines", []):
        spans = line.get("spans", [])
        line_text = "".join(s.get("content", "") for s in spans).strip()
        if line_text:
            texts.append(line_text)

    if not texts:
        return ""

    content = " ".join(texts)

    if block_type == "title":
        prefix = "#" * min(level + 1, 6) if level else "##"
        return f"{prefix} {content}"
    elif block_type in ("image_caption", "table_caption"):
        return f"*{content}*"
    else:
        return content


def rebuild_markdown(middle_json):
    """从 middle_json 重建完整 markdown，不丢弃任何内容"""
    if middle_json is None:
        return None

    if isinstance(middle_json, str):
        middle_json = json.loads(middle_json)

    pdf_info = middle_json.get("pdf_info", [])
    all_blocks = []

    for page_idx, page in enumerate(pdf_info):
        for block in page.get("para_blocks", []):
            block["_page"] = page_idx
            all_blocks.append(block)
        for block in page.get("discarded_blocks", []):
            block["_page"] = page_idx
            all_blocks.append(block)

    all_blocks.sort(key=lambda b: (b["_page"], b.get("bbox", [0, 0, 0, 0])[1]))

    md_lines = []
    for block in all_blocks:
        md_text = block_to_markdown(block)
        if md_text:
            md_lines.append(md_text)
            md_lines.append("")

    return "\n".join(md_lines)


@app.post("/file_parse")
async def parse_file(
    files: UploadFile = File(...),
    return_md: bool = Form(True),
    return_middle_json: bool = Form(False),
    backend: str = Form("pipeline"),
    parse_method: str = Form("txt"),
):
    from mineru.cli.common import do_parse

    content = await files.read()
    filename = files.filename
    suffix = Path(filename).suffix.lower()

    if suffix not in SUPPORTED_SUFFIXES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format: {suffix}. Supported: {', '.join(sorted(SUPPORTED_SUFFIXES))}"
        )

    name_without_ext = os.path.splitext(filename)[0]

    output_dir = tempfile.mkdtemp()

    try:
        do_parse(
            output_dir=output_dir,
            pdf_file_names=[filename],
            pdf_bytes_list=[content],
            p_lang_list=["ch"],
            backend=backend,
            parse_method=parse_method,
            f_dump_md=True,
            f_dump_middle_json=True,
            f_dump_model_output=False,
            f_dump_orig_pdf=False,
            f_dump_content_list=False,
            f_draw_layout_bbox=False,
            f_draw_span_bbox=False,
        )

        # 读取输出文件 - Office 文档输出到 office 目录，PDF/图片输出到 txt 目录
        office_suffixes = {".docx", ".pptx", ".xlsx"}
        sub_dir = "office" if suffix in office_suffixes else "txt"
        md_path = os.path.join(output_dir, filename, sub_dir, f"{filename}.md")
        middle_json_path = os.path.join(output_dir, filename, sub_dir, f"{filename}_middle.json")

        md_content = ""
        middle_json = None

        if os.path.exists(md_path):
            with open(md_path, "r", encoding="utf-8") as f:
                md_content = f.read()

        if os.path.exists(middle_json_path):
            with open(middle_json_path, "r", encoding="utf-8") as f:
                middle_json = json.load(f)

        # 用 middle_json 重建 markdown
        if middle_json:
            rebuilt_md = rebuild_markdown(middle_json)
            if rebuilt_md:
                md_content = rebuilt_md

        result = {
            "results": {
                name_without_ext: {
                    "md_content": md_content,
                }
            }
        }

        if return_middle_json:
            result["results"][name_without_ext]["middle_json"] = middle_json

        return result

    except Exception as e:
        import traceback
        return JSONResponse(status_code=500, content={
            "error": str(e),
            "traceback": traceback.format_exc(),
        })
    finally:
        shutil.rmtree(output_dir, ignore_errors=True)


@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
