import requests
import os
import time
import json
import shutil
import re

API_URL = "http://localhost:8000/file_parse"
PDF_DIR = "/Users/civi/Desktop/mineru"
OUTPUT_DIR = "/Users/civi/Desktop/mineru/output"


def parse_pdf(pdf_path):
    filename = os.path.basename(pdf_path)
    start = time.time()
    with open(pdf_path, "rb") as f:
        resp = requests.post(
            API_URL,
            files={"files": f},
            data={
                "return_md": True,
                "return_middle_json": True,
                "return_content_list": False,
                "return_images": False,
                "response_format_zip": False,
                "backend": "pipeline",
                "parse_method": "txt",
            },
            timeout=300,
        )
    elapsed = time.time() - start
    resp.raise_for_status()
    result = resp.json()
    key = os.path.splitext(filename)[0]
    middle_json = result["results"][key].get("middle_json")
    return middle_json, elapsed


def block_to_markdown(block):
    """将单个 block 转换为 markdown 文本"""
    block_type = block.get("type", "text")
    level = block.get("level", 0)

    # 提取文本
    texts = []
    for line in block.get("lines", []):
        spans = line.get("spans", [])
        line_text = "".join(s.get("content", "") for s in spans).strip()
        if line_text:
            texts.append(line_text)

    if not texts:
        return ""

    content = " ".join(texts)

    # 根据类型生成 markdown
    if block_type == "title":
        prefix = "#" * min(level + 1, 6) if level else "##"
        return f"{prefix} {content}"
    elif block_type == "image_caption":
        return f"*{content}*"
    elif block_type == "table_caption":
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
        # 收集所有 block（包括 discarded）
        para_blocks = page.get("para_blocks", [])
        discarded_blocks = page.get("discarded_blocks", [])

        for block in para_blocks:
            block["_page"] = page_idx
            block["_source"] = "para"
            all_blocks.append(block)

        for block in discarded_blocks:
            block["_page"] = page_idx
            block["_source"] = "discarded"
            all_blocks.append(block)

    # 按页面和位置排序（y坐标）
    all_blocks.sort(key=lambda b: (b["_page"], b.get("bbox", [0, 0, 0, 0])[1]))

    # 生成 markdown
    md_lines = []
    prev_page = -1

    for block in all_blocks:
        page = block["_page"]
        md_text = block_to_markdown(block)
        if not md_text:
            continue

        # 页面分隔（可选，取消注释启用）
        # if page != prev_page:
        #     md_lines.append(f"\n---\n<!-- Page {page + 1} -->\n")
        #     prev_page = page

        md_lines.append(md_text)
        md_lines.append("")

    return "\n".join(md_lines)


def clean_api_output():
    """清理 API 自动生成的任务文件夹"""
    for item in os.listdir(OUTPUT_DIR):
        item_path = os.path.join(OUTPUT_DIR, item)
        if os.path.isdir(item_path) and len(item) == 36 and item.count("-") == 4:
            shutil.rmtree(item_path)


def main():
    pdf_files = sorted([f for f in os.listdir(PDF_DIR) if f.endswith(".pdf")])
    print(f"找到 {len(pdf_files)} 个 PDF 文件\n")

    results = []
    for i, pdf_file in enumerate(pdf_files):
        pdf_path = os.path.join(PDF_DIR, pdf_file)
        name = os.path.splitext(pdf_file)[0]
        folder_path = os.path.join(OUTPUT_DIR, name)
        md_path = os.path.join(folder_path, name + ".md")

        try:
            middle_json, elapsed = parse_pdf(pdf_path)

            # 从 middle_json 重建 markdown
            md_content = rebuild_markdown(middle_json)

            if md_content is None:
                print(f"[{i + 1}/{len(pdf_files)}] {pdf_file} -> middle_json 为空")
                results.append({"file": pdf_file, "time": elapsed, "status": "no middle_json", "md_path": None})
                continue

            os.makedirs(folder_path, exist_ok=True)
            with open(md_path, "w", encoding="utf-8") as f:
                f.write(md_content)
            print(f"[{i + 1}/{len(pdf_files)}] {pdf_file} -> {elapsed:.2f}s")
            results.append({"file": pdf_file, "time": elapsed, "status": "ok", "md_path": md_path})
        except Exception as e:
            print(f"[{i + 1}/{len(pdf_files)}] {pdf_file} -> 失败: {e}")
            results.append({"file": pdf_file, "time": 0, "status": f"failed: {e}", "md_path": None})

    clean_api_output()

    print(f"\n完成: {sum(1 for r in results if r['status'] == 'ok')}/{len(results)} 成功")

    with open(os.path.join(OUTPUT_DIR, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
