import json
import requests
from pathlib import Path
from pydantic import BaseModel, Field
from typing import Literal, Optional

try:
    from pydantic import field_validator
except ImportError:
    from pydantic import validator as pydantic_validator

    def field_validator(*fields, mode="after", **kwargs):
        return pydantic_validator(*fields, pre=(mode == "before"), **kwargs)


def validate_model(model_cls: type[BaseModel], data: dict) -> BaseModel:
    if hasattr(model_cls, "model_validate"):
        return model_cls.model_validate(data)
    return model_cls.parse_obj(data)


def dump_model_json(model: BaseModel, **kwargs) -> str:
    if hasattr(model, "model_dump_json"):
        return model.model_dump_json(**kwargs)
    return model.json(**kwargs)


# ====================== 1. Pydantic Schema 定义 ======================
class JDAnalysis(BaseModel):
    """JD结构化解析结果模型"""
    job_title: Optional[str] = Field(description="岗位名称，无则为null")
    job_type: Literal["实习", "校招", "社招", "未知"] = Field(description="招聘类型，限定枚举值")
    direction: Optional[str] = Field(description="业务/技术方向，无则为null")
    required_skills: list[str] = Field(default_factory=list, description="必备技能列表，原文提取，无则空数组")
    preferred_skills: list[str] = Field(default_factory=list, description="优先/加分技能列表，原文提取，无则空数组")
    responsibilities: list[str] = Field(default_factory=list, description="岗位职责清单，无则空数组")
    requirements: list[str] = Field(default_factory=list, description="任职要求清单，无则空数组")
    difficulty: Literal["low", "medium", "high", "unknown"] = Field(description="岗位难度分级枚举")
    agent_related: bool = Field(description="是否与Agent智能体相关，True/False")
    rag_related: bool = Field(description="是否与RAG检索增强生成相关，True/False")
    summary: str = Field(description="JD整体自然语言总结，不可为空")

    @field_validator("difficulty", mode="before")
    @classmethod
    def normalize_difficulty(cls, value: str) -> str:
        """兼容模型输出中文难度，再统一成 schema 要求的英文枚举。"""
        difficulty_map = {
            "低": "low",
            "简单": "low",
            "low": "low",
            "中": "medium",
            "中等": "medium",
            "medium": "medium",
            "高": "high",
            "困难": "high",
            "high": "high",
            "未知": "unknown",
            "unknown": "unknown",
        }
        if isinstance(value, str):
            return difficulty_map.get(value.strip(), value)
        return value


class JDAnalyzeRequest(BaseModel):
    """JD解析请求体"""
    jd_text: str = Field(description="原始招聘JD文本输入")


class JDAnalyzeResponse(BaseModel):
    """统一接口响应体"""
    code: int = Field(default=200)
    msg: str = Field(default="success")
    data: JDAnalysis


# ====================== 2. DeepSeek API 硬编码配置 ======================
DEEPSEEK_CONFIG = {
    "api_key": "sk-4e6f6c5adaa742fd9bac6f189227525d",
    "base_url": "https://api.deepseek.com",
    "model_name": "deepseek-v4-pro",
    "temperature": 0.1,
    "timeout": 60

#     LLM_API_KEY=sk-4e6f6c5adaa742fd9bac6f189227525d
# LLM_MODEL=deepseek-v4-pro
# LLM_BASE_URL=https://api.deepseek.com/chat/completions

}


# ====================== 3. Prompt 文件加载工具 ======================
def load_system_prompt() -> str:
    """读取根目录 /prompt.txt 作为系统提示词，不硬编码在代码中"""
    prompt_path = Path("./prompt.txt")
    if not prompt_path.exists():
        raise FileNotFoundError("缺少 prompt.txt 文件，请放置在程序同级目录")
    with open(prompt_path, "r", encoding="utf-8") as f:
        return f.read().strip()


# ====================== 4. DeepSeek LLM 客户端封装 ======================
class DeepSeekClient:
    def __init__(self):
        self.config = DEEPSEEK_CONFIG
        self.headers = {
            "Authorization": f"Bearer {self.config['api_key']}",
            "Content-Type": "application/json"
        }
        self.system_prompt = load_system_prompt()

    def parse_jd(self, jd_text: str) -> JDAnalysis:
        # 拼接完整提示词，替换占位符 {jd_text}
        final_prompt = self.system_prompt.replace("{jd_text}", jd_text.strip())
        payload = {
            "model": self.config["model_name"],
            "messages": [{"role": "user", "content": final_prompt}],
            "temperature": self.config["temperature"],
            "stream": False
        }
        # 调用DeepSeek真实API
        resp = requests.post(
            url=f"{self.config['base_url']}/v1/chat/completions",
            headers=self.headers,
            json=payload,
            timeout=self.config["timeout"]
        )
        resp.raise_for_status()
        llm_output = resp.json()["choices"][0]["message"]["content"].strip()
        # 解析JSON + Pydantic强制校验
        raw_dict = json.loads(llm_output)
        result = validate_model(JDAnalysis, raw_dict)
        return result


# ====================== 5. 顶层业务入口函数 ======================
def run_jd_analysis(raw_jd_content: str) -> JDAnalyzeResponse:
    # 入参校验
    req = JDAnalyzeRequest(jd_text=raw_jd_content)
    # 调用LLM解析
    client = DeepSeekClient()
    parse_result = client.parse_jd(req.jd_text)
    # 组装标准返回结构
    return JDAnalyzeResponse(data=parse_result)


# ====================== 6. 程序入口测试 ======================
if __name__ == "__main__":
    # 测试JD样例
    test_jd_content = """
    社招 AI Agent开发工程师
    技术方向：大模型RAG智能体落地
    岗位职责：
    1. 搭建企业RAG知识库系统
    2. 设计多Agent协作流程
    任职要求：
    必备技能：Python、LangChain、Milvus、FastAPI
    加分技能：DeepSeek微调、LLMOps、Streamlit
    要求3年以上大模型开发经验，岗位难度高
    """
    # 执行完整解析流程
    response = run_jd_analysis(test_jd_content)
    # 格式化输出JSON
    print(dump_model_json(response, indent=2, ensure_ascii=False))
