from typing import Dict, List, Optional, Tuple
from base_agent import BaseAgent


def get_agent_config(agent_name: str, configs: Dict[str, dict]) -> dict:
    """Get the configuration for a specific agent.

    Args:
        agent_name: The name of the agent configuration to get
        configs: Dictionary of available configurations

    Returns:
        dict: The agent configuration if found, None otherwise
    """
    return configs.get(agent_name)


def list_available_configs(configs: Dict[str, dict]) -> list:
    """Get a list of all available agent configurations.

    Args:
        configs: Dictionary of available configurations

    Returns:
        list: List of available agent configuration names
    """
    return list(configs.keys())


def handle_add_agent(config_name: str, configs: Dict[str, dict], existing_agents: Dict[str, BaseAgent]) -> Tuple[bool, str]:
    """Handle the ADD command for adding a new agent.

    Args:
        config_name: Name of the configuration to add
        configs: Dictionary of available configurations
        existing_agents: Dictionary of currently active agents

    Returns:
        Tuple[bool, str]: (success status, message)
    """
    config = get_agent_config(config_name, configs)
    if config is None:
        return False, f"Configuration '{config_name}' not found."

    agent_name = config["name"]
    if agent_name in existing_agents:
        return False, f"Agent {agent_name} already exists."

    return True, agent_name


def handle_remove_agent(agent_name: str, existing_agents: Dict[str, BaseAgent]) -> Tuple[bool, str]:
    """Handle the REMOVE command for removing an agent.

    Args:
        agent_name: Name of the agent to remove
        existing_agents: Dictionary of currently active agents

    Returns:
        Tuple[bool, str]: (success status, message)
    """
    if agent_name not in existing_agents:
        return False, f"Agent {agent_name} not found."
    return True, agent_name


def handle_reload_agent(agent_name: str, configs: Dict[str, dict], existing_agents: Dict[str, BaseAgent]) -> Tuple[bool, str, Optional[BaseAgent]]:
    """Handle the RELOAD command for reloading an agent.

    Args:
        agent_name: Name of the agent to reload
        configs: Dictionary of available configurations
        existing_agents: Dictionary of currently active agents

    Returns:
        Tuple[bool, str, Optional[BaseAgent]]: (success status, message, new agent instance if successful)
    """
    if agent_name not in existing_agents:
        return False, f"Agent {agent_name} not found.", None

    config = get_agent_config(agent_name, configs)
    if config is None:
        return False, f"Configuration '{agent_name}' not found.", None

    new_agent = BaseAgent(**config)
    return True, agent_name, new_agent
