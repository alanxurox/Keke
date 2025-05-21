# Python interpreter
python := "{{env_var('VIRTUAL_ENV')}}/bin/python"

# Install dependencies
install package="":
    #!/usr/bin/env bash
    if [ -n "{{package}}" ]; then
        pip install {{package}} && pip freeze > requirements.txt
    else
        pip install -r requirements.txt
    fi

# Run tests
test:
    {{python}} -m pytest test_app.py -v

# Clean up Python cache files
clean:
    #!/usr/bin/env bash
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
    {{python}} -m flake8 .
    {{python}} -m mypy .

# Format code
format:
    {{python}} -m black .
    {{python}} -m isort .

# Default recipe
default:
    @just --list 