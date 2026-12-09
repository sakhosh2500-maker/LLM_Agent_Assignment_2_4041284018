from autogen_agentchat.agents import AssistantAgent

from utils import load_prompt


def create_storyteller(model_client):
    return AssistantAgent(
        name="Storyteller",
        model_client=model_client,
        system_message=load_prompt("storyteller"),
    )
