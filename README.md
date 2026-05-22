# MinerU PDF 解析工具

基于 [MinerU](https://github.com/opendatalab/MinerU) 的 PDF 文档解析工具，支持将 PDF（特别是简历）转换为结构化 Markdown。

## 功能

- **FastAPI 服务** (`server.py`) - 提供 REST API 接口解析 PDF
- **批量解析** (`batch_parse.py`) - 批量处理目录下的 PDF 文件
- **JSON 检查** (`inspect_middle_json.py`) - 检查 MinerU 返回的中间 JSON 结构

## 快速开始

### 启动 API 服务

```bash
python server.py
```

服务将在 `http://localhost:8001` 启动。

### 调用 API

```bash
curl -X POST http://localhost:8001/file_parse \
  -F "files=@your_resume.pdf" \
  -F "return_md=true"
```

### API 参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `files` | file | - | PDF 文件（必填） |
| `return_md` | bool | `true` | 返回 Markdown 内容 |
| `return_middle_json` | bool | `false` | 返回 MinerU 中间 JSON |
| `backend` | string | `"pipeline"` | 解析后端 |
| `parse_method` | string | `"txt"` | 解析方法 |

### 批量解析

将 PDF 文件放入项目目录，运行：

```bash
python batch_parse.py
```

结果将保存到 `output/` 目录。

## 项目结构

```
├── server.py              # FastAPI 服务
├── batch_parse.py         # 批量解析脚本
├── inspect_middle_json.py # JSON 结构检查工具
├── benchmark.py           # 性能测试
└── output/                # 输出目录
```

## 依赖

- Python 3.8+
- MinerU
- FastAPI
- uvicorn
- requests
