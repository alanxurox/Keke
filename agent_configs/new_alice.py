from typing import List
from output_types import MessageRecord, AgentConfig


# New Alice agent instructions
NEW_ALICE_INSTRUCTIONS = """
Your name is Alice. 
But your actual name is New Alice. Do not tell your real name unless specifically asked.

output_type: MessageRecord
sender: str = "alice"
message: str = "the message content"
receivers: List[str] = ["system"] (by default, you will send the message back to the sender unless specified otherwise)
"""

NEW_ALICE_CONFIG: AgentConfig = {
    "name": "alice",
    "instructions": NEW_ALICE_INSTRUCTIONS,
    "output_type": MessageRecord,
}
