# llm-text-service 学习导览

这是一个“最小 LLM 后端服务”学习项目。

它的目标不是做复杂 Agent，也不是一次性做完整 RAG，而是先练会以后所有 LLM 应用都会反复用到的基础能力：

- 用 FastAPI 写 HTTP 接口
- 接收 JSON 请求体，返回 JSON 响应体
- 从 `.env` 读取 API key 和模型配置
- 用 `httpx` 发送 HTTP POST 请求调用大模型
- 处理超时、网络失败、非 200 响应、坏格式响应
- 写日志，方便排查慢请求和失败原因
- 用 pytest 写测试，并通过 mock 避免真实调用模型

## 你应该从哪里开始看

建议按这个顺序读代码：

1. `README.md`

   先理解项目目标、运行方式和接口长什么样。

2. `app/main.py`

   这里是 FastAPI 入口。先看 `/summarize` 和 `/keywords` 两个接口是怎么定义的。

3. `app/schemas.py`

   这里定义请求和响应的数据结构。你会看到 `text` 为什么不能为空，接口为什么能自动返回 422。

4. `app/services.py`

   这里是业务逻辑。摘要怎么组织 prompt，关键词怎么要求模型返回 JSON，坏格式时怎么兜底。

5. `app/llm_client.py`

   这里是真正调用大模型 API 的地方。重点看 timeout、retry、异常处理和 API key 为什么不能打印。

6. `app/config.py`

   这里负责读取 `.env`。理解配置和代码分离，是工程项目的基本习惯。

7. `app/logging_config.py`

   这里配置日志输出到 `logs/app.log`。

8. `tests/`

   最后看测试。测试里没有真的调用大模型，而是用 monkeypatch 假装模型返回结果。

## 目录结构

```text
llm-text-service/
  app/
    __init__.py
    main.py
    config.py
    llm_client.py
    schemas.py
    services.py
    logging_config.py
  tests/
    test_api.py
    test_services.py
  logs/
    app.log
  README.md
  requirements.txt
  pytest.ini
  .env.example
  .gitignore
```

## 每个文件的作用

| 文件 | 作用 |
| --- | --- |
| `app/main.py` | FastAPI 入口，定义 `/summarize` 和 `/keywords` 接口，把业务错误转成 HTTP 错误响应。 |
| `app/schemas.py` | 定义请求体和响应体，例如 `TextRequest`、`SummaryResponse`、`KeywordsResponse`。 |
| `app/services.py` | 写业务逻辑：生成 prompt、调用 LLM、解析摘要和关键词。 |
| `app/llm_client.py` | 封装 LLM HTTP POST 调用，处理 timeout、retry、非 200、坏 JSON、网络错误。 |
| `app/config.py` | 从 `.env` 读取 `LLM_API_KEY`、`LLM_BASE_URL`、`LLM_MODEL` 等配置。 |
| `app/logging_config.py` | 配置日志文件 `logs/app.log`。 |
| `tests/test_api.py` | 测接口层，例如接口是否返回正确 JSON、空文本是否返回 422。 |
| `tests/test_services.py` | 测服务层和 LLM 客户端，例如 API key 缺失、重试、关键词坏格式兜底。 |
| `.env.example` | 环境变量示例，可以复制成 `.env`。 |
| `.gitignore` | 忽略 `.env`、缓存、日志等不应该提交的文件。 |
| `requirements.txt` | 项目依赖列表。 |

## 一次请求是怎么流动的

以 `POST /keywords` 为例：

```text
用户发送 HTTP POST
        |
        v
app/main.py
FastAPI 接收请求，校验请求体
        |
        v
app/schemas.py
TextRequest 确认 text 存在且不为空
        |
        v
app/services.py
extract_keywords 组织 prompt，要求模型返回 JSON
        |
        v
app/llm_client.py
call_llm 用 httpx 请求大模型 API
        |
        v
app/config.py
读取 .env 里的 API key、base url、model
        |
        v
大模型 API 返回结果
        |
        v
app/services.py
解析 {"keywords":[...]}，坏格式时做兜底
        |
        v
app/main.py
返回 JSON 响应，并写日志
```

`POST /summarize` 的调用链类似，只是业务逻辑会返回 `summary`。

## 运行目标是什么

跑起来以后，你要验证这几件事：

1. 服务能启动。
2. `/docs` 能看到两个接口。
3. `/summarize` 能接收 JSON，并返回 JSON。
4. `/keywords` 返回的是数组，不是自然语言句子。
5. `.env` 控制 API key，不写死在代码里。
6. 没有 API key、空文本、模型失败时，接口返回清晰错误。
7. `logs/app.log` 里能看到接口名、文本长度、耗时、成功或失败原因。
8. `pytest` 能通过，而且测试不会真实调用大模型。

## 环境变量

先复制示例文件：

```cmd
copy .env.example .env
```

然后编辑 `.env`：

```env
LLM_API_KEY=your_api_key_here
LLM_BASE_URL=https://api.example.com/v1/chat/completions
LLM_MODEL=your-model-name
LLM_TIMEOUT_SECONDS=30
LLM_MAX_RETRIES=2
LLM_RETRY_DELAY_SECONDS=0.5
```

重点理解：

- `LLM_API_KEY`：调用模型的密钥，不能写死进代码，也不要提交到 GitHub。
- `LLM_BASE_URL`：模型 API 地址。
- `LLM_MODEL`：要调用的模型名称。
- `LLM_TIMEOUT_SECONDS`：请求最多等多久，避免程序一直卡住。
- `LLM_MAX_RETRIES`：失败后最多重试几次，不能无限重试。
- `LLM_RETRY_DELAY_SECONDS`：每次重试之间等多久。

## 安装依赖

进入项目目录：

```cmd
cd D:\develop\AgentWorkLearn\stage_0\llm-text-service
```

激活你已有的 conda 环境：

```cmd
conda activate stage_0
```

安装依赖：

```cmd
pip install -r requirements.txt
```

## 启动服务

```cmd
uvicorn app.main:app --reload
```

这里的意思是：

- `uvicorn`：启动 ASGI Web 服务。
- `app.main`：找到 `app/main.py`。
- `app`：找到 `main.py` 里的 `app = FastAPI(...)`。
- `--reload`：代码改动后自动重启，适合开发学习。

启动后打开：

```text
http://127.0.0.1:8000/docs
```

这个页面是 FastAPI 自动生成的接口文档。

## 接口示例

摘要接口：

```cmd
curl -X POST http://127.0.0.1:8000/summarize ^
  -H "Content-Type: application/json" ^
  -d "{\"text\":\"这是一段测试文本，用来验证摘要接口是否能正常返回 JSON。\"}"
```

期望响应：

```json
{
  "summary": "这是摘要...",
  "latency_ms": 123
}
```

关键词接口：

```cmd
curl -X POST http://127.0.0.1:8000/keywords ^
  -H "Content-Type: application/json" ^
  -d "{\"text\":\"熟悉 Python、RAG、Agent、FastAPI，有大模型应用经验。\"}"
```

期望响应：

```json
{
  "keywords": ["Python", "RAG", "Agent", "FastAPI"],
  "latency_ms": 98
}
```

## 运行测试

```cmd
pytest
```

测试重点：

- `test_api.py` 测 HTTP 接口行为。
- `test_services.py` 测业务逻辑和 LLM 调用失败场景。
- 测试不会真实调用大模型，而是 mock `call_llm` 或 `httpx.Client`。

如果你想学习测试，可以先从这几个问题入手：

- 为什么测试里不应该真的调大模型？
- monkeypatch 替换了哪个函数？
- 为什么接口测试要用 `TestClient`？
- 为什么坏格式关键词不会让程序崩溃？

## 日志怎么看

日志文件：

```text
logs/app.log
```

你可以重点看这些信息：

- `endpoint=summarize` 或 `endpoint=keywords`
- `text_length=...`
- `latency_ms=...`
- `success=true`
- `success=false reason=...`

工程习惯：

- 可以记录输入长度。
- 不要一开始就记录完整用户输入。
- 绝对不要记录完整 API key。

## 常见错误

### 1. 没有配置 API key

响应示例：

```json
{
  "detail": "LLM API key is not configured"
}
```

说明程序没有从 `.env` 读到 `LLM_API_KEY`。

### 2. text 为空

响应通常是 `422`。

这是 Pydantic schema 在接口入口处拦下来的。

### 3. 模型接口超时或网络失败

响应示例：

```json
{
  "detail": "LLM request failed after retries"
}
```

说明程序已经重试过，但还是失败。

### 4. 关键词模型返回坏格式

如果模型没有返回标准 JSON，`services.py` 会尝试兜底解析，尽量仍然返回关键词数组。

## 学完这个项目你应该能回答

- HTTP API 和 LLM API 是什么关系？
- 什么是 POST 请求？
- JSON 请求体和 JSON 响应体是什么？
- 为什么 API key 不能写死在代码里？
- timeout 是解决什么问题？
- retry 为什么不能无限重试？
- 为什么 `/keywords` 最好让模型返回 JSON？
- FastAPI 里的 Pydantic schema 有什么用？
- 日志里为什么不能记录 API key？
- 如果模型返回了坏 JSON，你怎么处理？
- 如果请求慢，是网络慢、模型慢还是代码慢，你怎么定位？
- 这个项目后续怎么升级成 RAG 或 Agent？

## 后续怎么升级

这个项目是地基。后面可以这样升级：

1. 把 `httpx.Client` 改成 `httpx.AsyncClient`，学习异步接口。
2. 增加一个 `/chat` 接口，学习多轮对话。
3. 接入文档切分和向量数据库，升级成 RAG。
4. 增加工具函数和工具选择，升级成简单 Agent。
5. 增加 trace id，学习更完整的日志和排查链路。
