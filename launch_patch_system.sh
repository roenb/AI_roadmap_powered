#!/bin/bash

# Bash script to create a virtual environment and run apply_patches.py on macOS/Linux

# Define the virtual environment path and requirements file
VENV_PATH="patches-venv"
REQUIREMENTS_PATH="requirements-patches.txt"

# --- Functions for colored output ---
print_info() {
    echo "🚀 $1"
}
print_action() {
    echo "🔄 $1"
}
print_success() {
    echo "✅ $1"
}
print_error() {
    echo "❌ ERROR: $1" >&2
}
# ---

# Check if the virtual environment directory exists, if not, create it
if [ ! -d "$VENV_PATH" ]; then
    print_info "Creating virtual environment: $VENV_PATH..."
    python3 -m venv "$VENV_PATH"
    if [ $? -ne 0 ]; then
        print_error "Failed to create virtual environment."
        exit 1
    fi
else
    print_info "Virtual environment '$VENV_PATH' already exists."
fi

# Activate the virtual environment
print_action "Activating virtual environment..."
source "$VENV_PATH/bin/activate"
if [ $? -ne 0 ]; then
    print_error "Virtual environment activation script not found or failed to activate!"
    exit 1
fi

# Set Python's I/O encoding to UTF-8
print_action "Setting Python encoding to UTF-8..."
export PYTHONIOENCODING="utf-8"

# Upgrade pip and install all requirements from the single source of truth
print_action "Upgrading pip..."
pip install --upgrade pip

print_action "Installing all dependencies from $REQUIREMENTS_PATH..."
if [ -f "$REQUIREMENTS_PATH" ]; then
    pip install --upgrade -r "$REQUIREMENTS_PATH"
    if [ $? -ne 0 ]; then
        print_error "Failed to install dependencies from $REQUIREMENTS_PATH."
        deactivate
        exit 1
    fi
else
    print_error "$REQUIREMENTS_PATH file not found! Cannot proceed."
    deactivate
    exit 1
fi

# --- NEW: Verify that the 'black' module is installed ---
print_action "Verifying 'black' module installation..."
python -c "import black" > /dev/null 2>&1
if [ $? -ne 0 ]; then
    print_error "'black' module not found in the virtual environment. Please ensure it is in '$REQUIREMENTS_PATH'."
    deactivate
    exit 1
fi
print_success "'black' module found. Ready to proceed."
# ---

# Run the patch management script
print_info "Running apply_patches.py with watch mode..."
python apply_patches.py --watch

# Deactivate the virtual environment upon script completion or interruption
deactivate
print_success "Script finished. Virtual environment deactivated."