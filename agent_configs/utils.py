from output_types import AgentConfig
from typing import Dict, List, Optional, Tuple
import importlib
import os
import sys

# Add the project root to Python path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# sys.path.insert(0, PROJECT_ROOT)
AGENT_CONFIGS_DIR = os.path.join(PROJECT_ROOT, 'agent_configs')


def get_agent_config(agent_name: str) -> AgentConfig:
    """Get the configuration for a specific agent by scanning the current directory.

    Args:
        agent_name: The name of the agent configuration to get

    Returns:
        dict: The agent configuration if found, None otherwise
    """

    try:
        # Import the module
        module = importlib.import_module(
            f'.{agent_name}', package='agent_configs')

        # Get the config variable (e.g., ALICE_CONFIG for alice.py)
        config_var_name = f"{agent_name.upper()}_CONFIG"
        if hasattr(module, config_var_name):
            config = getattr(module, config_var_name)
            return AgentConfig(**config)
    except Exception as e:
        print(f"Error loading module {agent_name}: {e}")

    return None


def list_agent_configs() -> List[str]:
    """List all available agent configurations by scanning the agent_configs directory.

    Returns:
        List[str]: A list of agent names found in the config files
    """
    agent_names = []

    # Scan the agent_configs directory
    for filename in os.listdir(AGENT_CONFIGS_DIR):
        # Skip __init__.py and other non-config files
        if not filename.endswith('.py') or filename.startswith('__') or filename == 'utils.py':
            continue

        # Get the agent name from the filename (remove .py extension)
        agent_name = filename[:-3]

        # Try to get the config to verify it's valid
        if get_agent_config(agent_name) is not None:
            agent_names.append(agent_name)

    return agent_names
