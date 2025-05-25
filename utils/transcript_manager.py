from __future__ import annotations
import json
import os
from datetime import datetime
from typing import List, Dict, Any, Optional


class TranscriptManager:
    """Utility class for storing and retrieving speech transcripts.

    Each transcript entry is stored in a JSONL file (one JSON object per line)
    to make appending cheap and to avoid corrupting the whole file on a bad write.
    The schema for each item is::

        {
            "timestamp": "2025-05-23T12:34:56.123Z",
            "speaker": "self" | "guest" | "unknown",
            "text": "spoken words here"
        }

    """

    def __init__(self, filepath: str = "keke_transcripts.jsonl"):
        self.filepath = filepath
        # Ensure the directory exists
        os.makedirs(os.path.dirname(filepath) or ".", exist_ok=True)

    # ---------------------------------------------------------------------
    # Public helper methods
    # ---------------------------------------------------------------------
    def add(self, text: str, speaker: str = "unknown", timestamp: Optional[datetime] = None):
        """Append a new transcript entry to the JSONL file."""
        if not text:
            return  # Ignore empty strings

        entry = {
            "timestamp": (timestamp or datetime.utcnow()).isoformat() + "Z",
            "speaker": speaker,
            "text": text.strip(),
        }
        with open(self.filepath, "a", encoding="utf-8") as f:
            json.dump(entry, f, ensure_ascii=False)
            f.write("\n")

    def load(self, limit: int | None = None) -> List[Dict[str, Any]]:
        """Load transcripts.

        Args:
            limit: Maximum number of newest entries to load. If ``None`` (default), load all.
        """
        if not os.path.isfile(self.filepath):
            return []

        with open(self.filepath, "r", encoding="utf-8") as f:
            lines = f.readlines()

        if limit is not None:
            lines = lines[-limit:]

        return [json.loads(line) for line in lines]

    # ------------------------------------------------------------------
    # Convenience helpers
    # ------------------------------------------------------------------
    def clear(self):
        """Delete transcript file (useful for tests)."""
        if os.path.exists(self.filepath):
            os.remove(self.filepath) 