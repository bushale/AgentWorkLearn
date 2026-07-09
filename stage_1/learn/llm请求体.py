import json
from typing import Optional, Dict, Any


def call_llm(
    prompt: str,
    temperature: float = 0.2,
    max_tokens: int = 1024,
    model: str = "gpt-3.5-turbo",
    system_prompt: str = "你是专业助手，回答简洁准确",
    output_schema: Optional[Dict[str, Any]] = None
) -> str:
    """
    通用 LLM 调用函数，组装完整请求体并模拟请求
    :param prompt: 用户输入问题
    :param temperature: 随机度 0~2
    :param max_tokens: 最大输出token长度（仅限制模型返回内容）
    :param model: 指定大模型名称
    :param system_prompt: 系统角色提示词
    :param output_schema: 结构化输出约束JSON schema
    :return: 模拟返回的文本结果
    """
    # 1. 组装 messages 对话上下文
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": prompt}
    ]

    # 2. 构建完整请求体（标准LLM请求结构）
    request_body = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens
    }

    # 3. 如果传入结构化schema，增加response_format约束输出格式
    if output_schema is not None:
        request_body["response_format"] = {
            "type": "json_object",
            "schema": output_schema
        }

    # 打印完整请求体，直观查看所有字段
    print("=" * 60)
    print("【完整LLM请求体】")
    print(json.dumps(request_body, ensure_ascii=False, indent=2))
    print("=" * 60)

    # 模拟接口返回，实际场景这里是调用http接口
    mock_response = f"模拟模型输出，temperature={temperature}，输出最大限制{max_tokens}token"
    return mock_response


# ---------------------- 测试示例 ----------------------
if __name__ == "__main__":
    # 定义结构化输出schema：要求返回固定json结构
    student_schema = {
        "type": "object",
        "properties": {
            "name": {"type": "string"},
            "age": {"type": "integer"},
            "score": {"type": "number"}
        },
        "required": ["name", "age", "score"]
    }

    # 调用1：结构化任务，低temperature=0，稳定输出JSON
    res1 = call_llm(
        prompt="生成一名学生的考试信息",
        temperature=0.0,
        max_tokens=512,
        output_schema=student_schema
    )
    print("\n模拟返回结果1：", res1)

    print("\n" + "-"*50 + "\n")

    # 调用2：创意写作，高temperature=1，自由发散
    res2 = call_llm(
        prompt="写一段短科幻小故事",
        temperature=1.0,
        max_tokens=800,
        model="gpt-4"
    )
    print("模拟返回结果2：", res2)