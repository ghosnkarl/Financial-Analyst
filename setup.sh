#!/bin/bash

# Financial Analyst LangGraph - Setup Script
# This script sets up the backend, frontend, and machine learning modules

set -e  # Exit on error

echo "========================================================================"
echo "Financial Analyst LangGraph - Setup Script"
echo "========================================================================"
echo ""

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}==>${NC} $1"
}

print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

# Check if Python is installed
print_status "Checking Python installation..."
if ! command -v python3 &> /dev/null; then
    print_error "Python 3 is not installed. Please install Python 3.11 or higher."
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
print_success "Python $PYTHON_VERSION found"

# Check if Node.js is installed
print_status "Checking Node.js installation..."
if ! command -v node &> /dev/null; then
    print_error "Node.js is not installed. Please install Node.js 18 or higher."
    exit 1
fi

NODE_VERSION=$(node --version)
print_success "Node.js $NODE_VERSION found"

echo ""
echo "========================================================================"
echo "Step 1: Setting up Backend"
echo "========================================================================"
echo ""

cd backend

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    print_status "Creating Python virtual environment..."
    python3 -m venv venv
    print_success "Virtual environment created"
else
    print_warning "Virtual environment already exists, skipping creation"
fi

# Activate virtual environment
print_status "Activating virtual environment..."
source venv/bin/activate

# Install Python dependencies
print_status "Installing backend dependencies..."
pip install --upgrade pip
pip install -r requirements.txt
print_success "Backend dependencies installed"

# Initialize database
print_status "Initializing database..."
python scripts/init_database.py
print_success "Database initialized"

# Deactivate virtual environment
deactivate

cd ..

echo ""
echo "========================================================================"
echo "Step 2: Setting up Machine Learning Module"
echo "========================================================================"
echo ""

cd machine_learning

# Create virtual environment if it doesn't exist
if [ ! -d ".venv" ]; then
    print_status "Creating Python virtual environment for ML module..."
    python3 -m venv .venv
    print_success "ML virtual environment created"
else
    print_warning "ML virtual environment already exists, skipping creation"
fi

# Activate virtual environment
print_status "Activating ML virtual environment..."
source .venv/bin/activate

# Install ML dependencies
print_status "Installing ML dependencies..."
pip install --upgrade pip
pip install -r requirements.txt
print_success "ML dependencies installed"

# Deactivate virtual environment
deactivate

cd ..

echo ""
echo "========================================================================"
echo "Step 3: Setting up Frontend"
echo "========================================================================"
echo ""

cd frontend

# Install npm dependencies
print_status "Installing frontend dependencies..."
npm install
print_success "Frontend dependencies installed"

cd ..

echo ""
echo "========================================================================"
echo "Setup Complete!"
echo "========================================================================"
echo ""
print_success "All components have been set up successfully!"
echo ""
echo "Next steps:"
echo ""
echo "1. Backend Server:"
echo "   cd backend"
echo "   source venv/bin/activate"
echo "   uvicorn main:app --reload"
echo ""
echo "2. Frontend Server (in a new terminal):"
echo "   cd frontend"
echo "   npm run dev"
echo ""
echo "3. Open your browser:"
echo "   http://localhost:3000"
echo ""
print_warning "Don't forget to set up your .env files with API keys!"
echo "   - machine_learning/.env (OPENAI_API_KEY required)"
echo ""
echo "========================================================================"
