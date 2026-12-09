from autogen_agentchat.agents import AssistantAgent

from utils import load_prompt


def create_author(model_client):
    return AssistantAgent(
        name="Author",
        model_client=model_client,
        system_message=load_prompt("author"),
    )
