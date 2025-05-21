#!/bin/bash

# Make the script executable
# chmod +x setup.sh

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print status messages
print_status() {
    echo -e "${GREEN}==>${NC} $1"
}

# Function to print error messages
print_error() {
    echo -e "${RED}Error:${NC} $1"
}

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check if running on macOS
if [[ "$OSTYPE" == "darwin"* ]]; then
    print_status "Detected macOS"
    
    # Check if Homebrew is installed
    if ! command_exists brew; then
        print_status "Installing Homebrew..."
        /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
    else
        print_status "Homebrew is already installed"
    fi
    
    # Install just if not installed
    if ! command_exists just; then
        print_status "Installing just..."
        brew install just
    else
        print_status "just is already installed"
    fi

# Check if running on Linux
elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
    print_status "Detected Linux"
    
    # Install just based on package manager
    if command_exists apt; then
        print_status "Installing just using apt..."
        sudo apt update
        sudo apt install -y just
    elif command_exists dnf; then
        print_status "Installing just using dnf..."
        sudo dnf install -y just
    elif command_exists pacman; then
        print_status "Installing just using pacman..."
        sudo pacman -S --noconfirm just
    else
        print_status "Installing just using cargo..."
        if ! command_exists cargo; then
            curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
            source "$HOME/.cargo/env"
        fi
        cargo install just
    fi
else
    print_error "Unsupported operating system"
    exit 1
fi

# Create Python virtual environment if it doesn't exist
if [ ! -d "keke" ]; then
    print_status "Creating Python virtual environment..."
    python3 -m venv keke
else
    print_status "Python virtual environment already exists"
fi

# Activate virtual environment
print_status "Activating virtual environment..."
source keke/bin/activate

# Install project dependencies
print_status "Installing project dependencies..."
just install

print_status "Setup complete! You can now use the project commands."
print_status "Run 'just' to see available commands."
print_status "For more information, see CLI.md" 
print_status "For more information, see CLI.md" 