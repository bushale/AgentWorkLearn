# jd-ai-analyzer

`jd-ai-analyzer` 是一个面向 AI 实习求职场景的小型 LLM 后端服务。它输入一段招聘 JD，调用 LLM，把自然语言岗位描述转换为稳定、可校验、可评测的结构化 JSON。

这个项目不是普通 prompt demo，重点是学习一个最小但完整的 LLM 应用工程链路：API 调用、Prompt 版本管理、结构化输出、Pydantic 校验、坏输出重试、Prompt 评测和 FastAPI 组织。

## 项目目标

- 输入招聘 JD，输出结构化 `JDAnalysis`
- 支持 `v1_basic`、`v2_rules`、`v3_few_shot` 三个 prompt 版本
- 模型输出必须经过 JSON 解析和 Pydantic schema 校验
- 模型坏输出时自动重试一次，仍失败则返回清晰错误
- 提供 20 条 JD 样本和 prompt 批量评测脚本
- pytest 使用 mock，不真实调用大模型

## 技术栈

- Python 3.11
- FastAPI
- Pydantic v1
- requests
- pytest
- uvicorn

## 目录结构

```text
jd-ai-analyzer/
  app/
    main.py            FastAPI 入口，定义 /analyze-jd
    config.py          读取 .env 配置
    llm_client.py      OpenAI-compatible LLM API 调用封装
    schemas.py         请求、响应、JDAnalysis schema
    prompt_loader.py   从 prompts/ 加载 prompt
    services.py        业务流程：prompt -> LLM -> parser -> schema
    parser.py          解析 JSON、markdown code block、坏格式
    logging_config.py  日志配置
  prompts/             三个 prompt 版本
  data/                20 条 JD 评测样本
  outputs/             评测结果和报告
  scripts/             prompt 评测脚本
  tests/               单元测试
```

## 环境变量配置

复制示例文件：

```powershell
Copy-Item .env.example .env
```

然后填写：

```env
LLM_API_KEY=your_api_key_here
LLM_MODEL=your-model-name
LLM_BASE_URL=https://api.openai.com/v1/chat/completions
LLM_TIMEOUT_SECONDS=30
LLM_MAX_RETRIES=2
LLM_RETRY_DELAY_SECONDS=0.5
LLM_TEMPERATURE=0
```

`LLM_BASE_URL` 使用 chat completions 完整地址。DeepSeek、OpenRouter 等 OpenAI-compatible 服务也可以使用。

## 安装依赖

```powershell
cd D:\develop\AgentWorkLearn\stage_1\jd-ai-analyzer
python -m pip install -r requirements.txt
```

## 启动服务

```powershell
uvicorn app.main:app --reload
```

启动后打开：

- API 文档：`http://127.0.0.1:8000/docs`
- 健康检查：`http://127.0.0.1:8000/health`

## 接口示例

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/analyze-jd `
  -ContentType "application/json" `
  -Body '{"text":"岗位：AI Agent 实习生，要求熟悉 Python、RAG、LangChain。","prompt_version":"v2_rules"}'
```

响应结构：

```json
{
  "analysis": {
    "job_title": "AI Agent 实习生",
    "job_type": "实习",
    "direction": "AI Agent / RAG 应用开发",
    "required_skills": ["Python", "RAG"],
    "preferred_skills": ["LangChain"],
    "responsibilities": [],
    "requirements": ["熟悉 Python、RAG、LangChain"],
    "difficulty": "medium",
    "agent_related": true,
    "rag_related": true,
    "summary": "该岗位偏向 AI Agent 和 RAG 应用开发。"
  },
  "prompt_version": "v2_rules",
  "latency_ms": 123
}
```

## Prompt 版本说明

- `v1_basic`：基础字段说明，约束较弱，容易出现中文难度枚举等 schema 漂移。
- `v2_rules`：加入固定枚举、布尔判断、数组字段等硬规则。
- `v3_few_shot`：在强规则基础上加入正负示例，当前离线评测综合分最高。

当前 `outputs/eval_report.md` 的 mock 评测选择 `v3_few_shot`。原因是 few-shot 示例能减少枚举值漂移、布尔字段误判和数组格式错误。真实模型效果请运行真实评测脚本确认。

## 评测数据说明

`data/jd_samples.jsonl` 包含 20 条样本，每行一条：

```json
{"id":"jd_001","text":"岗位：AI Agent 实习生...","expected":{"job_type":"实习","agent_related":true,"rag_related":true}}
```

评测重点字段：

- `job_type`
- `agent_related`
- `rag_related`

## 运行评测脚本

离线学习模式，不调用真实 LLM：

```powershell
python scripts/evaluate_prompts.py --mock
```

真实模型评测，使用 `.env` 中的 LLM 配置：

```powershell
python scripts/evaluate_prompts.py
```

输出文件：

- `outputs/results.jsonl`
- `outputs/eval_report.md`

报告包含样本数量、prompt 版本、JSON 合法率、Schema 通过率、三个核心字段准确率、典型失败案例、最终 prompt 选择和下一版改进方向。

## 运行测试

```powershell
python -m pytest -q
```

测试不会调用真实大模型，覆盖：

- prompt 正常加载
- prompt 版本不存在时报错
- 纯 JSON 解析
- markdown code block JSON 解析
- 坏 JSON 清晰报错
- 合法 schema 校验
- 非法枚举校验失败
- `/analyze-jd` 正常返回
- 空文本返回 422
- LLM 坏输出时接口返回 502，不崩溃
- service 坏输出重试一次

## 当前限制

- 不做 RAG、Agent Loop、Tool Calling、数据库、前端和用户系统
- schema 字段较少，适合阶段一学习，不追求覆盖所有招聘信息
- 评测集是小样本，真实 prompt 选择需要更多 JD 和人工复核
- LLM 输出修复只重试一次，不做复杂自动纠错链路

## 下一阶段如何升级到 RAG

1. 增加 JD、简历、岗位知识的文档导入。
2. 做 chunking、embedding 和向量数据库检索。
3. 在 `/analyze-jd` 前加入相关岗位知识召回。
4. 把 prompt 输入从“只有 JD”升级为“JD + 检索上下文”。
5. 增加 RAG 评测：召回命中率、答案引用、结构化字段准确率。

## 阶段一通过标准

- `uvicorn app.main:app --reload` 能启动
- `/docs` 能看到 `/analyze-jd`
- `/analyze-jd` 能返回结构化 JSON
- 模型坏输出不会让服务崩溃
- 至少 3 个 prompt 版本
- 至少 20 条 JD 样本
- 有 `eval_report.md`
- `pytest` 全部通过
- README 中命令可直接执行
