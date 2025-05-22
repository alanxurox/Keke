from typing import Dict
from .system import SYSTEM_CONFIG
from .alice import ALICE_CONFIG
from .new_alice import NEW_ALICE_CONFIG
from .bob import BOB_CONFIG
from .utils import get_agent_config, list_available_configs

# Agent configurations
AGENT_CONFIGS: Dict[str, dict] = {
    "system": SYSTEM_CONFIG,
    "alice": ALICE_CONFIG,
    "alice_new": NEW_ALICE_CONFIG,
    "bob": BOB_CONFIG
}

__all__ = [
    'AGENT_CONFIGS',
    'get_agent_config',
    'list_available_configs',
    'SYSTEM_CONFIG',
    'ALICE_CONFIG',
    'NEW_ALICE_CONFIG',
    'BOB_CONFIG',
    'BASE_CONFIG'
]
