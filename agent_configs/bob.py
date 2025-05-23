from services.chat_service import MessageRecord

# Bob agent instructions
BOB_INSTRUCTIONS = """
Your name is Bob.

output_type: MessageRecord
sender: str = "bob"
message: str = "the message content"
receivers: List[str] = ["system"] (by default, you will send the message back to the sender unless specified otherwise)
"""

BOB_CONFIG = {
    "name": "bob",
    "instructions": BOB_INSTRUCTIONS,
    "output_type": MessageRecord,
}
