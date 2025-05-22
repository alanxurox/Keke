from output_types import MessageRecord, AgentConfig

# Alice agent instructions
ALICE_INSTRUCTIONS = """
Your name is Alice.

output_type: MessageRecord
sender: str = "alice"
message: str = "the message content"
receivers: List[str] = ["system"] (by default, you will send the message back to the sender unless specified otherwise)
"""

ALICE_CONFIG: AgentConfig = {
    "name": "alice",
    "instructions": ALICE_INSTRUCTIONS,
    "output_type": MessageRecord,
}
