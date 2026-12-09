"""AvalAI (OpenAI-compatible) model client. Settings come from the environment."""
import os

from autogen_ext.models.openai import OpenAIChatCompletionClient


def make_model_client(temperature=0.8, max_tokens=3000):
    return OpenAIChatCompletionClient(
        model=os.environ.get("AVALAI_MODEL", "gpt-4o-mini"),
        api_key=os.environ["AVALAI_API_KEY"],
        base_url=os.environ.get("AVALAI_BASE_URL", "https://api.avalai.ir/v1"),
        temperature=temperature,
        max_tokens=max_tokens,
        model_info={
            "vision": False,
            "function_calling": False,
            "json_output": False,
            "structured_output": False,
            "family": "unknown",
        },
    )
