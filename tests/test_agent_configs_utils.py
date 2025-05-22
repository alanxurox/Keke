import os
import pytest
from agent_configs import get_agent_config, list_agent_configs
from output_types import AgentConfig


def test_get_agent_config_existing():
    """Test getting an existing agent config."""
    # Test with alice config
    config = get_agent_config("alice")
    assert config is not None
    assert isinstance(config, AgentConfig)
    assert config.name == "alice"
    assert hasattr(config, "instructions")


def test_get_agent_config_nonexistent():
    """Test getting a non-existent agent config."""
    config = get_agent_config("nonexistent_agent")
    assert config is None


def test_get_agent_config_invalid_file():
    """Test getting an agent config from an invalid file."""
    # Create a temporary invalid Python file in agent_configs
    agent_configs_dir = os.path.join(os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))), 'agent_configs')
    invalid_file = os.path.join(agent_configs_dir, "invalid_agent.py")

    try:
        with open(invalid_file, "w") as f:
            f.write("this is not valid python code")

        config = get_agent_config("invalid_agent")
        assert config is None
    finally:
        # Clean up
        if os.path.exists(invalid_file):
            os.remove(invalid_file)


def test_get_agent_config_missing_config_var():
    """Test getting an agent config from a file without the expected config variable."""
    # Create a temporary Python file without the config variable in agent_configs
    agent_configs_dir = os.path.join(os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))), 'agent_configs')
    no_config_file = os.path.join(agent_configs_dir, "no_config_agent.py")

    try:
        with open(no_config_file, "w") as f:
            f.write("# This file has no config variable\n")

        config = get_agent_config("no_config_agent")
        assert config is None
    finally:
        # Clean up
        if os.path.exists(no_config_file):
            os.remove(no_config_file)


def test_list_agent_configs():
    """Test listing all available agent configs."""
    configs = list_agent_configs()

    # Should return a list
    assert isinstance(configs, list)

    # Should contain known agent names
    assert "alice" in configs
    assert "bob" in configs
    assert "system" in configs

    # Should not contain utils.py or __init__.py
    assert "utils" not in configs
    assert "__init__" not in configs

    # All listed configs should be valid
    for config_name in configs:
        config = get_agent_config(config_name)
        assert config is not None
        assert isinstance(config, AgentConfig)
        assert config.name == config_name
