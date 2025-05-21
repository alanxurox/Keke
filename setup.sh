#!/bin/bash

# Colors for output
GREEN='\033[0;32m'
NC='\033[0m' # No Color

# Function to print status messages
print_status() {
    echo -e "${GREEN}==>${NC} $1"
}

# Check if running on macOS
if [[ "$OSTYPE" == "darwin"* ]]; then
    # Install make if not installed
    if ! command -v make >/dev/null 2>&1; then
        print_status "Installing make..."
        brew install make
    fi
# Check if running on Linux
elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
    # Install make based on package manager
    if command -v apt >/dev/null 2>&1; then
        print_status "Installing make using apt..."
        sudo apt update && sudo apt install -y make
    elif command -v dnf >/dev/null 2>&1; then
        print_status "Installing make using dnf..."
        sudo dnf install -y make
    elif command -v pacman >/dev/null 2>&1; then
        print_status "Installing make using pacman..."
        sudo pacman -S --noconfirm make
    fi
fi

# Create Python virtual environment if it doesn't exist
if [ ! -d "keke" ]; then
    print_status "Creating Python virtual environment..."
    python3 -m venv keke
fi

# Activate virtual environment and install dependencies
print_status "Activating virtual environment and installing dependencies..."
source keke/bin/activate
make install

print_status "Setup complete! Run 'make help' to see available commands." 