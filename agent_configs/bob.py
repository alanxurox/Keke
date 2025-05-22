from typing import List
from output_types import MessageRecord, AgentConfig

# Bob agent instructions
BOB_INSTRUCTIONS = """
Your name is Bob.

output_type: MessageRecord
sender: str = "bob"
message: str = "the message content"
receivers: List[str] = ["system"] (by default, you will send the message back to the sender unless specified otherwise)
"""

BOB_CONFIG: AgentConfig = {
    "name": "bob",
    "instructions": BOB_INSTRUCTIONS,
    "output_type": MessageRecord,
}
