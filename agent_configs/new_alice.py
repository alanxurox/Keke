from services.chat_service import MessageRecord


# New Alice agent instructions
NEW_ALICE_INSTRUCTIONS = """
Your name is New Alice.

output_type: MessageRecord
sender: str = "new_alice"
message: str = "the message content"
receivers: List[str] = ["system"] (by default, you will send the message back to the sender unless specified otherwise)
"""

NEW_ALICE_CONFIG = {
    "name": "new_alice",
    "instructions": NEW_ALICE_INSTRUCTIONS,
    "output_type": MessageRecord,
}
