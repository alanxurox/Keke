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
	fi
	@echo "Installing dependencies..."
	@. $(VENV)/bin/activate && \
	make install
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
demo: 
	$(PYTHON) $(or $(filter-out $@,$(MAKECMDGOALS)),$(file),demo.py)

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


# Show help
help:
	@echo "Available commands:"
	@echo "  make setup                     - Set up the development environment"
	@echo "  make install <package_name>    - Install a package and update requirements.txt"
	@echo "  make install                   - Install all dependencies from requirements.txt"
	@echo "  make test                      - Run all tests in tests/ directory"
	@echo "  make test <target_file>        - Run tests for specified target file (e.g., make test my_module)"
	@echo "  make demo <python_file>        - Run specified file directly (default: demo.py)"
	@echo "  make clean                     - Remove Python cache files"
	@echo "  make help                      - Show this help message"

# Allow passing arguments to install target
%:
	@: 