.PHONY: install test clean lint format help

# Python interpreter
PYTHON = python3

# Default target
.DEFAULT_GOAL := help

# Install dependencies
install:
	@if [ "$(filter-out $@,$(MAKECMDGOALS))" != "" ]; then \
		pip install $(filter-out $@,$(MAKECMDGOALS)) && pip freeze > requirements.txt; \
	else \
		pip install -r requirements.txt; \
	fi

# Run tests
test:
	$(PYTHON) -m pytest test_app.py -v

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
	@echo "  make install <package_name>      - Install a package and update requirements.txt"
	@echo "  make install                     - Install all dependencies from requirements.txt"
	@echo "  make test                        - Run tests"
	@echo "  make clean                       - Remove Python cache files"
	@echo "  make lint                        - Run linting checks"
	@echo "  make format                      - Format code using black and isort"
	@echo "  make help                        - Show this help message"

# Allow passing arguments to install target
%:
	@: 