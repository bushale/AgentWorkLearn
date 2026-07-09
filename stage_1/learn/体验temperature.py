import requests
import json

# 1. 配置你的密钥和接口地址
API_KEY = "sk-4e6f6c5adaa742fd9bac6f189227525d"  # 替换成你自己的key
BASE_URL = "https://api.deepseek.com/v1/chat/completions"
MODEL_NAME = "deepseek-v4-pro"  # 通用对话模型

# LLM_API_KEY=sk-4e6f6c5adaa742fd9bac6f189227525d
# LLM_MODEL=deepseek-v4-pro
# LLM_BASE_URL=https://api.deepseek.com

def deepseek_chat(prompt: str, temperature: float):
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "temperature": temperature,
        "max_tokens": 100000
    }
    resp = requests.post(BASE_URL, headers=headers, json=payload)
    if resp.status_code != 200:
        return f"接口报错：{resp.status_code}, {resp.text}"
    data = resp.json()
    return data["choices"][0]["message"]["content"]


if __name__ == "__main__":
    question = "写一段无骨鸡爪的推销词，要求生动有趣，吸引人。"

    print("==================== temperature = 0 第一次请求 ====================")
    res0_1 = deepseek_chat(question, temperature=0)
    print(res0_1)

    print("\n==================== temperature = 0 第二次请求（相同问题） ====================")
    res0_2 = deepseek_chat(question, temperature=0)
    print(res0_2)

    print("\n==================== temperature = 1 第一次请求 ====================")
    res1_1 = deepseek_chat(question, temperature=1)
    print(res1_1)

    print("\n==================== temperature = 1 第二次请求（相同问题） ====================")
    res1_2 = deepseek_chat(question, temperature=1)
    print(res1_2)