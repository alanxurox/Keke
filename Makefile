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

# Check if test file exists
check-test-file:
	@if [ ! -f "$(or $(file),test.py)" ]; then \
		echo "Error: $(or $(file),test.py) not found. Creating empty test file..."; \
		echo "# Add your tests here" > $(or $(file),test.py); \
	fi

# Run pytest
test: check-test-file
	$(PYTHON) -m pytest $(or $(file),test.py) -v || true

# Run test.py
dev: $(PYTHON) $(or $(file),test.py)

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

# Run linting
lint:
	$(PYTHON) -m flake8 .
	$(PYTHON) -m mypy .

# Format code
format:
	$(PYTHON) -m black .
	$(PYTHON) -m isort .

# Show help
help:
	@echo "Available commands:"
	@echo "  make setup                     - Set up the development environment"
	@echo "  make install <package_name>    - Install a package and update requirements.txt"
	@echo "  make install                   - Install all dependencies from requirements.txt"
	@echo "  make test [file=test.py]       - Run pytest on specified file (default: test.py)"
	@echo "  make dev [file=test.py]        - Run specified file directly (default: test.py)"
	@echo "  make clean                     - Remove Python cache files"
	@echo "  make lint                      - Run linting checks"
	@echo "  make format                    - Format code using black and isort"
	@echo "  make help                      - Show this help message"

# Allow passing arguments to install target
%:
	@: 