from pydantic import BaseModel, Field
from typing import List, Optional
from agents import Tool


class AgentConfig(BaseModel):
    """Configuration for an agent.

    Attributes:
        name: The name of the agent
        instructions: The instructions for the agent
        model: The model to use for the agent
        tools: List of tools available to the agent
    """
    name: str
    instructions: str
    model: str = Field(default="gpt-4o-mini")
    tools: List[Tool] = Field(default_factory=list)
