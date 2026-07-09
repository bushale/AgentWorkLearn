# jd-ai-analyzer

`jd-ai-analyzer` 是一个面向 AI 实习求职场景的小型 LLM 后端服务。

它的任务很明确：输入一段招聘 JD，调用 LLM，把自然语言岗位描述转换成稳定、可校验、可评测的结构化 JSON。

这个项目不是为了堆功能，而是为了学习一个 LLM 应用从 demo 走向“小型工程”的最小闭环：

- 如何调用 LLM API
- 如何管理不同 prompt 版本
- 如何要求模型输出结构化 JSON
- 如何用 Pydantic 校验模型输出
- 如何处理模型坏输出
- 如何用测试保证服务稳定
- 如何用评测数据比较 prompt 效果
- 如何把这些能力组织成 FastAPI 后端服务

## 你会学到什么

做完并读懂这个项目，你应该能回答这些问题：

- 为什么 LLM 应用不能只写一个 prompt 就结束？
- 为什么结构化输出必须配合 schema 校验？
- 为什么 prompt 需要版本管理？
- 为什么 pytest 里不能真实调用大模型？
- 一个 FastAPI 接口如何组织业务逻辑、配置、模型调用和错误处理？
- 如何用一批样本粗略判断哪个 prompt 更好？
- 模型输出不是 JSON 时，服务应该怎样降级而不是直接崩溃？

这个项目故意不做 RAG、Agent Loop、Tool Calling、数据库和前端。阶段一的重点是：把一个自然语言任务变成稳定的结构化 LLM 服务。

## 项目目标

- 输入招聘 JD，输出结构化 `JDAnalysis`
- 支持 3 个 prompt 版本：`v1_basic`、`v2_rules`、`v3_few_shot`
- 模型输出必须经过 JSON 解析和 Pydantic schema 校验
- 模型坏输出时自动重试一次，仍失败则返回清晰错误
- 提供 20 条 JD 样本和 prompt 批量评测脚本
- pytest 使用 mock，不真实调用大模型
- `uvicorn app.main:app --reload` 可以直接启动服务

## 技术栈

- Python 3.11
- FastAPI：提供 HTTP API 和自动生成 `/docs`
- Pydantic：定义请求、响应和 LLM 输出 schema，兼容 v1/v2
- requests：调用 OpenAI-compatible Chat Completions API
- pytest：单元测试，不真实请求大模型
- uvicorn：启动 FastAPI 服务

## 目录结构

```text
jd-ai-analyzer/
  app/
    __init__.py
    main.py
    config.py
    llm_client.py
    schemas.py
    prompt_loader.py
    services.py
    parser.py
    logging_config.py
  prompts/
    jd_extract_v1_basic.txt
    jd_extract_v2_rules.txt
    jd_extract_v3_few_shot.txt
  data/
    jd_samples.jsonl
  outputs/
    results.jsonl
    eval_report.md
  scripts/
    evaluate_prompts.py
  tests/
    test_api.py
    test_prompt_loader.py
    test_parser.py
    test_schema.py
    test_services.py
  README.md
  requirements.txt
  .env.example
  .gitignore
```

## 文件学习指南

建议按下面顺序阅读代码，这样最容易理解项目链路。

1. `app/schemas.py`

   先看 schema，因为它定义了这个项目“什么才算合法输出”。

   重点看：

   - `AnalyzeJDRequest`：接口请求体
   - `JDAnalysis`：LLM 必须输出的结构化结果
   - `AnalyzeJDResponse`：接口响应体
   - `Literal` 枚举：限制 `job_type` 和 `difficulty` 不能乱写

2. `prompts/`

   再看 3 个 prompt 版本，理解 prompt 是如何逐步变强的。

   - `v1_basic`：只告诉模型要抽什么
   - `v2_rules`：加入严格字段、枚举、布尔判断规则
   - `v3_few_shot`：加入示例，减少模型自由发挥

3. `app/parser.py`

   模型经常不会老老实实只返回 JSON。它可能返回：

   ````text
   ```json
   {"job_type":"实习"}
   ```
   ````

   或者：

   ```text
   分析结果如下：{"job_type":"实习"}
   ```

   `parser.py` 的作用就是尽量把这些输出里的 JSON 对象提取出来。如果提取失败，抛出清晰的 `OutputParseError`。

4. `app/llm_client.py`

   这里封装真实 LLM API 调用。

   项目使用 OpenAI-compatible Chat Completions 格式，所以 DeepSeek、OpenRouter、OpenAI 等类似接口都可以适配。

5. `app/services.py`

   这是业务主流程，也是最值得重点读的文件。

   它负责：

   ```text
   加载 prompt
     -> 填入 JD
     -> 调用 LLM
     -> 解析 JSON
     -> Pydantic 校验
     -> 失败时构造修复 prompt 并重试一次
     -> 返回 AnalyzeJDResponse
   ```

6. `app/main.py`

   这里是 FastAPI 入口。

   它不直接写复杂业务逻辑，而是调用 `AnalysisService`。这样 API 层和业务层分开，后续更容易测试和维护。

7. `scripts/evaluate_prompts.py`

   这是 prompt 评测脚本。

   它会读取 `data/jd_samples.jsonl`，分别调用多个 prompt 版本，计算 JSON 合法率、Schema 通过率和关键字段准确率。

8. `tests/`

   最后看测试。测试能帮你理解哪些行为是项目的稳定边界。

## 一次请求是怎么流转的

接口请求：

```json
{
  "text": "岗位：AI Agent 实习生，要求熟悉 Python、RAG、LangChain...",
  "prompt_version": "v2_rules"
}
```

服务内部流程：

```text
用户请求 /analyze-jd
        |
FastAPI 接收 JSON
        |
AnalyzeJDRequest 校验 text 和 prompt_version
        |
prompt_loader 加载指定 prompt 文件
        |
services 把 JD 填入 prompt 模板
        |
llm_client 调用 LLM API
        |
parser 提取 JSON 对象
        |
JDAnalysis 校验字段和枚举
        |
返回 AnalyzeJDResponse
```

接口响应：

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

## 核心 Schema 解释

`JDAnalysis` 是这个项目的核心。

```python
class JDAnalysis(BaseModel):
    job_title: str | None
    job_type: Literal["实习", "校招", "社招", "未知"]
    direction: str | None
    required_skills: list[str]
    preferred_skills: list[str]
    responsibilities: list[str]
    requirements: list[str]
    difficulty: Literal["low", "medium", "high", "unknown"]
    agent_related: bool
    rag_related: bool
    summary: str
```

这里最重要的不是字段很多，而是字段稳定。

例如 `difficulty` 只能是：

```text
low / medium / high / unknown
```

不能让模型返回：

```text
比较难 / 中等偏上 / 超级难 / 还可以
```

这就是 schema 的价值：把模型的自由文本输出，压进程序可以稳定消费的数据结构里。

## 为什么要处理坏输出

LLM 经常会输出以下坏结果：

- JSON 外面包了一层 markdown code block
- JSON 前后带了解释文字
- 少了逗号或引号
- 枚举值不合法，例如 `difficulty: "比较难"`
- 字段类型不合法，例如 `required_skills` 返回了字符串而不是数组
- 多输出了 schema 之外的字段

本项目的处理策略：

```text
模型原始输出
  -> 去掉 markdown code block
  -> 尝试提取 JSON 对象
  -> json.loads
  -> JDAnalysis 校验
  -> 失败则重试一次
  -> 仍失败则 API 返回 502，但服务不崩溃
```

这个策略很简单，但已经具备一个 LLM 后端服务该有的基本稳定性。

## Prompt 版本说明

### v1_basic

基础版本，只告诉模型需要输出哪些字段。

优点：

- 简单
- 容易写
- 适合作为 baseline

缺点：

- 容易出现枚举漂移
- 容易输出 markdown
- 对 `agent_related`、`rag_related` 判断不够稳定

### v2_rules

规则增强版本，明确要求：

- 只输出 JSON
- 不要 schema 之外的字段
- 枚举值必须固定
- 数组字段必须是数组
- 布尔字段必须是 true/false
- 明确 Agent 和 RAG 的关键词判断规则

这个版本体现了 prompt 工程里很重要的一点：不要只告诉模型“做什么”，还要告诉模型“不能做什么”。

### v3_few_shot

few-shot 版本，在规则基础上增加示例。

示例的价值是给模型一个可模仿的输出形状，尤其适合稳定：

- 字段格式
- 枚举取值
- 数组拆分方式
- 正负样本判断

当前 `outputs/eval_report.md` 的 mock 评测选择 `v3_few_shot`。原因是它综合分最高，且 few-shot 示例能减少枚举值漂移、布尔字段误判和数组格式错误。

真实模型效果请运行真实评测脚本确认，因为不同模型对 prompt 的敏感度不完全一样。

## 环境变量配置

复制示例文件：

```cmd
copy .env.example .env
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

说明：

- `LLM_API_KEY`：模型服务的 API Key
- `LLM_MODEL`：模型名称
- `LLM_BASE_URL`：Chat Completions 完整地址
- `LLM_TIMEOUT_SECONDS`：单次请求超时时间
- `LLM_MAX_RETRIES`：LLM 客户端网络请求重试次数
- `LLM_RETRY_DELAY_SECONDS`：LLM 客户端网络重试间隔
- `LLM_TEMPERATURE`：建议结构化抽取任务设为 0，减少随机性

注意：项目里的业务层坏输出重试，和 `llm_client.py` 里的网络请求重试不是一回事。

- 网络重试：请求失败、超时、服务端错误时重试
- 坏输出重试：模型返回了内容，但内容不是合法 JSON 或不符合 schema

## 安装依赖

```cmd
cd D:\develop\AgentWorkLearn\stage_1\jd-ai-analyzer
python -m pip install -r requirements.txt
```

## 启动服务

```cmd
uvicorn app.main:app --reload
```

启动后打开：

- API 文档：`http://127.0.0.1:8000/docs`
- 健康检查：`http://127.0.0.1:8000/health`

## 接口示例

cmd 中调用接口：

```cmd
curl -X POST http://127.0.0.1:8000/analyze-jd ^
  -H "Content-Type: application/json" ^
  -d "{\"text\":\"岗位：AI Agent 实习生，要求熟悉 Python、RAG、LangChain。\",\"prompt_version\":\"v2_rules\"}"
```

也可以直接打开：

```text
http://127.0.0.1:8000/docs
```

然后在 Swagger UI 里测试 `/analyze-jd`。

## 评测数据说明

`data/jd_samples.jsonl` 包含 20 条样本，每行一条 JSON。

示例：

```json
{"id":"jd_001","text":"岗位：AI Agent 实习生...","expected":{"job_type":"实习","agent_related":true,"rag_related":true}}
```

为什么用 JSONL？

- 一行一个样本，方便追加
- 某一行坏了，不影响定位
- 适合流式处理大批量样本
- 很多机器学习和评测工具都常用这种格式

当前评测只看 3 个核心字段：

- `job_type`
- `agent_related`
- `rag_related`

这是有意控制范围。阶段一不是做复杂评测系统，而是先学会用最少指标比较 prompt。

## 运行评测脚本

离线学习模式，不调用真实 LLM：

```cmd
python scripts/evaluate_prompts.py --mock
```

真实模型评测，使用 `.env` 中的 LLM 配置：

```cmd
python scripts/evaluate_prompts.py
```

输出文件：

- `outputs/results.jsonl`
- `outputs/eval_report.md`

报告包含：

- 样本数量
- prompt 版本
- JSON 合法率
- Schema 通过率
- `agent_related` 准确率
- `rag_related` 准确率
- `job_type` 准确率
- 典型失败案例
- 最终选择哪个 prompt
- 下一版 prompt 如何改

## 如何理解评测指标

### JSON 合法率

表示模型输出能否被 `json.loads` 解析。

如果这个指标低，说明 prompt 对“只输出 JSON”的约束不够强。

### Schema 通过率

表示 JSON 虽然能解析，但字段类型、枚举值、必填字段是否符合 `JDAnalysis`。

如果 JSON 合法率高但 Schema 通过率低，通常说明：

- 枚举值漂移
- 数组字段类型错误
- 缺字段
- 多字段
- summary 为空

### 关键字段准确率

这里重点看：

- `agent_related`
- `rag_related`
- `job_type`

因为这个项目的业务价值主要来自岗位类型判断、Agent 相关性判断和 RAG 相关性判断。

## 运行测试

```cmd
python -m pytest -q
```

测试不会调用真实大模型。这样做有几个原因：

- 单元测试应该稳定、快速、便宜
- 大模型输出有随机性，不适合直接作为单元测试依赖
- API Key 不应该成为跑测试的前置条件
- 测试应该验证我们自己的代码逻辑，而不是验证模型服务是否可用

测试覆盖：

- prompt 能正常加载
- prompt 版本不存在时报错
- 纯 JSON 能解析
- markdown 代码块里的 JSON 能解析
- 坏 JSON 会报清晰错误
- 合法数据能通过 `JDAnalysis`
- 非法枚举会校验失败
- `/analyze-jd` 正常返回
- 空文本返回 422
- LLM 坏输出时接口不崩溃
- service 层会在坏输出后重试一次

## API 层和 Service 层为什么分开

`app/main.py` 只负责 HTTP 相关事情：

- 接收请求
- 调用 service
- 转换错误为 HTTP 状态码
- 暴露 `/docs`

`app/services.py` 负责业务流程：

- prompt 加载
- LLM 调用
- JSON 解析
- schema 校验
- 坏输出重试

这样拆分的好处是：

- API 测试可以 mock service
- service 测试可以 mock LLM
- 真实 LLM 不会进入 pytest
- 后续增加 CLI、批处理或队列任务时，可以复用 service

## 为什么 parser 单独成文件

很多初学项目会把 JSON 解析直接写在 service 里。这个项目单独拆出 `parser.py`，是为了强调一个 LLM 应用里的现实问题：模型输出不是总能按你想的格式来。

`parser.py` 只做一件事：从模型文本里拿到 JSON 对象。

这样有两个好处：

- 可以单独测试解析逻辑
- 后续要支持更复杂的修复策略，不会污染业务主流程

## 常见调试思路

### `/docs` 打不开

确认服务是否启动：

```cmd
curl http://127.0.0.1:8000/health
```

如果端口被占用，可以换端口：

```cmd
uvicorn app.main:app --reload --port 8001
```

### `/analyze-jd` 返回 422

这是请求体校验失败，通常是：

- `text` 为空
- `prompt_version` 不是 `v1_basic`、`v2_rules`、`v3_few_shot`
- JSON 格式写错

### `/analyze-jd` 返回 502

这是模型输出无法通过解析或 schema 校验，并且重试一次后仍失败。

可以检查：

- prompt 是否要求“只输出 JSON”
- 模型是否经常输出 markdown
- `difficulty` 是否输出了中文枚举
- 数组字段是否被输出成字符串

### 真实评测脚本失败

检查 `.env`：

- `LLM_API_KEY` 是否填写
- `LLM_MODEL` 是否存在
- `LLM_BASE_URL` 是否是 chat completions 完整地址
- 网络是否能访问模型服务

## 当前限制

- 不做 RAG
- 不做 Agent Loop
- 不做 Tool Calling
- 不做数据库
- 不做前端页面
- 不做用户登录
- 不做多轮对话
- schema 字段较少，适合阶段一学习
- 评测集是小样本，真实 prompt 选择需要更多 JD 和人工复核
- LLM 输出修复只重试一次，不做复杂自动纠错链路

## 下一阶段如何升级到 RAG

阶段二可以在这个项目上继续扩展，而不是推倒重来。

建议升级路线：

1. 增加 JD、简历、岗位知识文档。
2. 做文档切分，也就是 chunking。
3. 使用 embedding 模型把 chunk 转成向量。
4. 接入向量数据库，例如 FAISS、Milvus、Qdrant 或 pgvector。
5. 在 `/analyze-jd` 前先检索相关岗位知识。
6. 把 prompt 输入从“只有 JD”升级为“JD + 检索上下文”。
7. 在输出中增加引用来源，例如 `evidence` 字段。
8. 增加 RAG 评测：召回命中率、引用准确率、结构化字段准确率。

升级后的链路大概是：

```text
JD 文本
  -> 检索相关岗位知识
  -> 拼接 JD + context
  -> LLM 结构化抽取
  -> schema 校验
  -> 返回带 evidence 的分析结果
```

## 阶段一通过标准

- `uvicorn app.main:app --reload` 能启动
- `/docs` 能看到 `/analyze-jd`
- `/analyze-jd` 能返回结构化 JSON
- 模型坏输出不会让服务崩溃
- 至少 3 个 prompt 版本
- 至少 20 条 JD 样本
- 有 `outputs/eval_report.md`
- `python -m pytest -q` 全部通过
- README 中命令可直接在 cmd 执行

## 推荐学习顺序

如果你是为了学习，建议按这个顺序动手：

1. 先跑 `python -m pytest -q`，确认项目基线是绿的。
2. 启动服务，去 `/docs` 手动调用 `/analyze-jd`。
3. 修改 `v1_basic` prompt，观察坏输出是否增加。
4. 运行 `python scripts/evaluate_prompts.py --mock`，理解评测报告。
5. 配好 `.env` 后运行真实评测。
6. 给 `data/jd_samples.jsonl` 新增 5 条你自己找的 JD。
7. 对比 3 个 prompt 版本的指标变化。
8. 尝试给 `JDAnalysis` 增加一个字段，例如 `salary_mentioned: bool`。
9. 同步修改 prompt、schema、测试和评测脚本。
10. 再跑测试，确认改动没有破坏已有功能。

这 10 步跑完，你基本就走过了一遍小型 LLM 应用的完整工程闭环。
