# Set default shell
SHELL := /bin/zsh

# Python interpreter
PYTHON := python3
VENV := .venv

# Default target
.DEFAULT_GOAL := help

# Setup the development environment
setup:
	@echo "Setting up development environment..."
	@if [ ! -d "$(VENV)" ]; then \
		echo "Creating virtual environment..."; \
		$(PYTHON) -m venv $(VENV); \
		echo "Installing dependencies..."; \
		make activate && make install; \
	else \
		echo "Virtual environment already exists. Activating..."; \
		make activate; \
	fi

# Install dependencies
install:
	@if [ "$(filter-out $@,$(MAKECMDGOALS))" != "" ]; then \
		source $(VENV)/bin/activate && pip install $(filter-out $@,$(MAKECMDGOALS)) && \
		pip freeze > requirements.txt; \
	else \
		source $(VENV)/bin/activate && pip install -r requirements.txt && \
		pip freeze > requirements.txt; \
	fi

# Run pytest
test:
	@echo "Running tests..."
	@if [ -z "$(filter-out $@,$(MAKECMDGOALS))" ]; then \
		echo "Running all tests..."; \
		source $(VENV)/bin/activate && PYTHONPATH=$$PYTHONPATH:$$(pwd) pytest tests/*.py $(args); \
	else \
		source $(VENV)/bin/activate && PYTHONPATH=$$PYTHONPATH:$$(pwd) pytest tests/test_$(filter-out $@,$(MAKECMDGOALS)).py $(args); \
	fi

# Run test.py
run:
	$(PYTHON) $(or $(filter-out $@,$(MAKECMDGOALS)),$(file),app.py)

# Run terminal client
terminal:
	@echo "Starting terminal client..."
	@. $(VENV)/bin/activate && python -m chat_service.chat_client

# Activate virtual environment
activate:
	@echo "Activating virtual environment..."
	@. $(VENV)/bin/activate && echo "Python path: $$(which python)"

	# TODO: the make activate command is not working as expected.

# Clean up Python cache files
clean:
	find . -type d -name "__pycache__" -exec rm -r {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name "*.pyd" -delete
	find . -type f -name ".coverage" -delete
	find . -type d -name "*.egg-info" -exec rm -r {} +
	find . -type d -name "*.egg" -exec rm -r {} +
	find . -type d -name ".pytest_cache" -exec rm -r {} +
	find . -type d -name ".coverage" -exec rm -r {} +


# Voice demos
voice-demo:
	@echo "Running voice interaction demo..."
	$(PYTHON) demos/voice_demo.py

ambient-demo:
	@echo "Running ambient monitoring demo..."
	$(PYTHON) demos/ambient_demo.py

# Install voice dependencies
install-voice:
	@echo "Installing voice-specific dependencies..."
	@. $(VENV)/bin/activate && \
	pip install langchain langchain-community langchain-core langchain-openai langchain-text-splitters faiss-cpu pyaudio soundfile speech-recognition && \
	pip freeze > requirements.txt

# Test voice services
test-voice:
	@echo "Testing voice services..."
	$(PYTHON) -c "from chat_service import VoiceService, MemoryService, VectorStoreService; print('Voice services imported successfully')"

# Show help
help:
	@echo "Available commands:"
	@echo "  make setup                     - Set up the development environment"
	@echo "  make install <package_name>    - Install a package and update requirements.txt"
	@echo "  make install                   - Install all dependencies from requirements.txt"
	@echo "  make install-voice             - Install voice-specific dependencies"
	@echo "  make test                      - Run all tests in tests/ directory"
	@echo "  make test <target_file>        - Run tests for specified target file (e.g., make test my_module)"
	@echo "  make test-voice                - Test voice services import"
	@echo "  make run <python_file>         - Run specified file directly (default: app.py)"
	@echo "  make terminal                  - Start the terminal client"
	@echo "  make activate                  - Activate the virtual environment"
	@echo "  make voice-demo                - Run voice interaction demo"
	@echo "  make ambient-demo              - Run ambient monitoring demo"
	@echo "  make clean                     - Remove Python cache files"
	@echo "  make help                      - Show this help message"

# Allow passing arguments to install target
%:
	@: