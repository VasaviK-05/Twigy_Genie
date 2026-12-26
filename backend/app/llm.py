import os

import httpx
from dotenv import load_dotenv


load_dotenv()

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

MODEL = os.getenv(
    "GENIE_MODEL",
    "openai/gpt-oss-120b"
)


async def chat_completion(
    messages,
    tools=None,
    tool_choice="auto"
):

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise RuntimeError("GROQ_API_KEY is missing")

    payload = {
        "model": MODEL,
        "messages": messages,
        "temperature": 0.2,
        "max_completion_tokens": 1500
    }

    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = tool_choice

    print("LLM REQUEST STARTED", flush=True)

    async with httpx.AsyncClient(timeout=60) as client:

        response = await client.post(
            GROQ_API_URL,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json=payload
        )

        print(
            "LLM HTTP STATUS:",
            response.status_code,
            flush=True
        )

        if response.status_code == 429:
            raise RuntimeError("LLM API rate limit exceeded")

        if response.status_code != 200:
            raise RuntimeError(
                f"LLM API returned HTTP {response.status_code}: {response.text[:2000]}"
            )

        result = response.json()

        return {
            "message": result["choices"][0]["message"],
            "usage": result.get("usage", {})
        }