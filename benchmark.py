import requests
import time
import statistics

API_URL = "http://localhost:8000/file_parse"
PDF_PATH = "/Users/civi/Desktop/mineru/【高级前端工程师_深圳 15-30K】章耀鹤 5年 (1).pdf"
RUNS = 5

def run_once():
    start = time.time()
    with open(PDF_PATH, "rb") as f:
        resp = requests.post(
            API_URL,
            files={"files": f},
            data={
                "return_md": True,
                "return_middle_json": False,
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
    return elapsed

def main():
    print(f"测试文件: {PDF_PATH}")
    print(f"测试次数: {RUNS}")
    print("-" * 40)

    times = []
    for i in range(RUNS):
        try:
            elapsed = run_once()
            times.append(elapsed)
            print(f"第 {i+1} 次: {elapsed:.2f}s")
        except Exception as e:
            print(f"第 {i+1} 次失败: {e}")

    if times:
        print("-" * 40)
        print(f"平均耗时: {statistics.mean(times):.2f}s")
        print(f"最快: {min(times):.2f}s")
        print(f"最慢: {max(times):.2f}s")
        if len(times) > 1:
            print(f"标准差: {statistics.stdev(times):.2f}s")

if __name__ == "__main__":
    main()
