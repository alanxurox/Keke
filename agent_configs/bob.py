from chat_service import MessageRecord
from agent_tools import base_tools

# Bob agent instructions
BOB_INSTRUCTIONS = """
Your name is Bob.

You have access to the following tools:
- current_time_tool: Get the current time
- list_active_agents_tool: List all active agents

output_type: MessageRecord
sender: str = "bob"
message: str = "the message content"
receivers: List[str] = ["system"] (by default, you will send the message back to the sender unless specified otherwise)
"""

BOB_CONFIG = {
    "name": "bob",
    "instructions": BOB_INSTRUCTIONS,
    "output_type": MessageRecord,
    "tools": base_tools,
}
