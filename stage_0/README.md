阶段 0：工程地基，7-10 天
为什么学：Agent 本质上不是“会聊天”，而是一个软件系统。招聘里写 Python、API、FastAPI、Git、JSON，不是装饰项。你如果不会自己写服务，后面 RAG/Agent 都只能停留在“让 AI 帮我写过”。
学习顺序：
Python 项目结构：src/、tests/、main.py、requirements.txt、.env
JSON：dict <-> json、文件读写、字段缺失处理
HTTP：GET/POST、headers、body、status code、timeout
requests 或 httpx：调用普通 API
FastAPI：写 POST 接口，接收 JSON，返回 JSON
异常处理：超时、空响应、格式错误、重试
日志：记录请求、耗时、错误
Git：.gitignore、commit、README


阶段产出：llm-text-service
必须实现：
POST /summarize：输入 { "text": "..." }，返回 { "summary": "...", "latency_ms": 123 }
POST /keywords：输入文本，返回关键词数组
.env 读取 API key，不能写死在代码里
API 调用设置 timeout
失败自动重试 2 次
有 logs/app.log
有 README：安装、运行、接口示例、错误说明
过关标准：
你能解释 HTTP API 和 LLM API 的关系。
你能独立写一个 POST 请求。
你知道 JSON 请求体和响应体是什么。
程序报错时，你能自己定位是环境、网络、参数还是代码问题。


阶段 0 项目：llm-text-service
目标：做一个最小 LLM 后端服务。它接收 HTTP 请求，调用大模型 API，返回 JSON 结果，并具备工程里的基础能力：环境变量、超时、重试、日志、README。
你不是在做复杂 Agent，而是在练 Agent/RAG 项目都会依赖的地基：
会写 FastAPI 接口
会发 HTTP POST 请求
会处理 JSON 请求体和响应体
会读取 .env 里的 API key
会处理 API 失败、超时、格式异常
会写日志和 README
技术栈建议
Python
FastAPI
uvicorn
httpx 或 requests
python-dotenv
pydantic
pytest
建议优先用 httpx，因为后面异步 API、Agent 工具调用也常见。
推荐目录结构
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
    test_services.py
    test_api.py
  logs/
  README.md
  requirements.txt
  .env.example
  .gitignore
各文件职责：
main.py          FastAPI 入口，定义 /summarize 和 /keywords
config.py        读取环境变量，比如 API key、base url、model
llm_client.py    封装调用 LLM API 的 POST 请求
schemas.py       定义请求体和响应体
services.py      写 summarize / extract_keywords 的业务逻辑
logging_config.py 配置日志写入 logs/app.log
tests/           写测试
必须实现的接口
POST /summarize
请求：
{
  "text": "这里是一段很长的文本..."
}
响应：
{
  "summary": "这是摘要...",
  "latency_ms": 123
}
要求：
text 不能为空。
如果文本太短，可以直接返回简短摘要，或者仍然调用模型。
返回必须是 JSON。
必须记录接口耗时。
POST /keywords
请求：
{
  "text": "熟悉 Python、RAG、Agent、FastAPI，有大模型应用经验。"
}
响应：
{
  "keywords": ["Python", "RAG", "Agent", "FastAPI"],
  "latency_ms": 98
}
要求：
返回关键词数组，不是自然语言句子。
如果模型返回格式不对，要做兜底处理或报清晰错误。
最好让模型输出 JSON，再由程序解析。
LLM 调用要求
你需要在 llm_client.py 里封装一个函数，例如：
def call_llm(prompt: str) -> str:
    ...
它必须做到：
使用 .env 读取 API_KEY
使用 HTTP POST 请求调用模型
设置 timeout，比如 30 秒
失败后自动重试 2 次
如果 3 次都失败，抛出清晰异常
不要把 API key 打印到日志里
.env.example 示例：
LLM_API_KEY=your_api_key_here
LLM_BASE_URL=https://api.example.com/v1/chat/completions
LLM_MODEL=your-model-name
注意：真正的 .env 不要提交到 GitHub。
错误处理要求
你至少要处理这些情况：
用户没传 text
text 是空字符串
LLM API key 没配置
LLM API 超时
LLM API 返回非 200
LLM API 返回内容不是预期 JSON
网络连接失败
API 返回错误时，不要让用户看到一大串 Python traceback。应该返回类似：
{
  "detail": "LLM request failed after retries"
}
日志要求
必须有：
logs/app.log
日志至少记录：
请求接口名
输入文本长度
调用模型耗时
是否成功
失败原因
不要记录完整 API key。用户输入可以先记录长度，不要一开始就记录完整文本，这是工程习惯。
测试要求
至少写 6 个 pytest 测试：
1. /summarize 正常返回 summary
2. /keywords 正常返回 keywords
3. text 为空时返回 422 或 400
4. API key 缺失时能给出清晰错误
5. LLM 调用失败时会重试
6. LLM 返回坏格式时不会让程序崩溃
测试里不要真的调用大模型。你可以 mock call_llm，也就是假装模型返回结果。
README 必须包含
项目简介
技术栈
目录结构
环境变量配置
安装依赖
启动服务
接口示例
运行测试
常见错误
下一步计划
接口示例要写真实命令，比如：
curl -X POST http://127.0.0.1:8000/summarize ^
  -H "Content-Type: application/json" ^
  -d "{\"text\":\"这是一段测试文本\"}"
过关标准
你完成后，应该能做到：
uvicorn app.main:app --reload 能启动服务
/docs 页面能看到两个接口
POST /summarize 能返回摘要 JSON
POST /keywords 能返回关键词数组
.env 控制 API key，不写死
API 请求有 timeout
失败自动重试 2 次
logs/app.log 有日志
pytest 能通过
README 里的命令别人照着能跑
你要真正掌握的东西
做完后我会问你这些：
HTTP API 和 LLM API 是什么关系？
什么是 POST 请求？
JSON 请求体和 JSON 响应体是什么？
为什么 API key 不能写死在代码里？
timeout 是解决什么问题？
retry 为什么不能无限重试？
为什么 /keywords 最好让模型返回 JSON？
FastAPI 里的 Pydantic schema 有什么用？
日志里为什么不能记录 API key？
如果模型返回了坏 JSON，你怎么处理？
如果请求慢，是网络慢、模型慢还是代码慢，你怎么定位？
这个项目后续怎么升级成 RAG 或 Agent？