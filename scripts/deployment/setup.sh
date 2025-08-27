#!/bin/bash

# JIRA Resource Allocation System Setup Script
# This script helps set up the complete system with all dependencies

set -e  # Exit on error

echo "🚀 JIRA Resource Allocation System - Setup Script"
echo "=================================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if script is run with correct permissions
check_permissions() {
    if [[ $EUID -eq 0 ]]; then
        print_error "This script should not be run as root"
        exit 1
    fi
}

# Check system requirements
check_requirements() {
    print_status "Checking system requirements..."
    
    # Check Python version
    if command -v python3 &> /dev/null; then
        PYTHON_VERSION=$(python3 --version | cut -d" " -f2 | cut -d"." -f1,2)
        REQUIRED_VERSION="3.11"
        
        if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" = "$REQUIRED_VERSION" ]; then
            print_success "Python $PYTHON_VERSION found"
        else
            print_error "Python 3.11+ required, found $PYTHON_VERSION"
            exit 1
        fi
    else
        print_error "Python 3 not found. Please install Python 3.11+"
        exit 1
    fi
    
    # Check pip
    if ! command -v pip3 &> /dev/null; then
        print_error "pip3 not found. Please install pip"
        exit 1
    fi
    
    # Check git
    if ! command -v git &> /dev/null; then
        print_warning "Git not found. Some features may not work"
    fi
    
    # Check Docker (optional)
    if command -v docker &> /dev/null; then
        print_success "Docker found"
        HAS_DOCKER=true
    else
        print_warning "Docker not found. Docker deployment will not be available"
        HAS_DOCKER=false
    fi
    
    # Check PostgreSQL
    if command -v psql &> /dev/null; then
        print_success "PostgreSQL client found"
    else
        print_warning "PostgreSQL client not found. You'll need to install PostgreSQL"
    fi
}

# Create virtual environment
setup_venv() {
    print_status "Setting up Python virtual environment..."
    
    if [ ! -d "venv" ]; then
        python3 -m venv venv
        print_success "Virtual environment created"
    else
        print_warning "Virtual environment already exists"
    fi
    
    # Activate virtual environment
    source venv/bin/activate
    
    # Upgrade pip
    pip install --upgrade pip
    
    print_success "Virtual environment activated"
}

# Install dependencies
install_dependencies() {
    print_status "Installing Python dependencies..."
    
    if [ -f "requirements.txt" ]; then
        pip install -r requirements.txt
        print_success "Dependencies installed"
    else
        print_error "requirements.txt not found"
        exit 1
    fi
}

# Setup configuration
setup_config() {
    print_status "Setting up configuration..."
    
    if [ ! -f ".env" ]; then
        if [ -f ".env.example" ]; then
            cp .env.example .env
            print_success "Configuration file created from template"
            print_warning "Please edit .env file with your settings before running the system"
        else
            print_error ".env.example not found"
            exit 1
        fi
    else
        print_warning "Configuration file .env already exists"
    fi
}

# Setup database
setup_database() {
    print_status "Database setup..."
    
    read -p "Do you want to set up PostgreSQL database? (y/n): " -n 1 -r
    echo
    
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        read -p "Enter database name [jira_allocation]: " DB_NAME
        DB_NAME=${DB_NAME:-jira_allocation}
        
        read -p "Enter database user [postgres]: " DB_USER
        DB_USER=${DB_USER:-postgres}
        
        read -s -p "Enter database password: " DB_PASSWORD
        echo
        
        # Try to create database
        if command -v createdb &> /dev/null; then
            if createdb -U $DB_USER $DB_NAME 2>/dev/null; then
                print_success "Database $DB_NAME created"
            else
                print_warning "Database creation failed or database already exists"
            fi
        else
            print_warning "createdb command not found. Please create database manually"
        fi
        
        # Update .env file
        sed -i.bak "s|DATABASE_URL=.*|DATABASE_URL=postgresql://$DB_USER:$DB_PASSWORD@localhost:5432/$DB_NAME|" .env
        print_success "Database configuration updated in .env"
    fi
}

# Download AI model (optional)
setup_ai_model() {
    print_status "AI Model setup..."
    
    read -p "Do you want to pre-download the AI model? This will download ~13GB (y/n): " -n 1 -r
    echo
    
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        print_status "Downloading Mistral 7B model (this may take a while)..."
        
        # Create models directory
        mkdir -p models
        
        # Download model using Python
        python3 -c "
from transformers import AutoTokenizer, AutoModelForCausalLM
import os

model_name = 'mistralai/Mistral-7B-Instruct-v0.2'
cache_dir = './models'

print('Downloading tokenizer...')
tokenizer = AutoTokenizer.from_pretrained(model_name, cache_dir=cache_dir)

print('Downloading model...')
model = AutoModelForCausalLM.from_pretrained(
    model_name,
    cache_dir=cache_dir,
    torch_dtype='float16',
    low_cpu_mem_usage=True
)

print('Model downloaded successfully!')
" 2>/dev/null && print_success "AI model downloaded" || print_error "Model download failed"
    fi
}

# Test installation
test_installation() {
    print_status "Testing installation..."
    
    # Test imports
    python3 -c "
import sys
try:
    import fastapi
    import transformers
    import sqlalchemy
    import jira
    print('✓ All required packages imported successfully')
except ImportError as e:
    print(f'✗ Import error: {e}')
    sys.exit(1)
" && print_success "Package imports successful" || print_error "Package import failed"
    
    # Test configuration
    if [ -f ".env" ]; then
        print_success "Configuration file exists"
    else
        print_error "Configuration file missing"
    fi
}

# Docker setup
setup_docker() {
    if [ "$HAS_DOCKER" = true ]; then
        print_status "Docker setup..."
        
        read -p "Do you want to set up Docker deployment? (y/n): " -n 1 -r
        echo
        
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            if [ ! -f ".env.docker" ]; then
                cp .env.docker.example .env.docker 2>/dev/null || cp .env .env.docker
                print_success "Docker environment file created"
            fi
            
            # Check if docker-compose is available
            if command -v docker-compose &> /dev/null || docker compose version &> /dev/null; then
                print_success "Docker Compose available"
                print_status "You can now run: docker-compose up -d"
            else
                print_warning "Docker Compose not found"
            fi
        fi
    fi
}

# Create startup script
create_startup_script() {
    print_status "Creating startup script..."
    
    cat > start.sh << 'EOF'
#!/bin/bash

# JIRA Resource Allocation System Startup Script

echo "🚀 Starting JIRA Resource Allocation System..."

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found. Please run setup.sh first"
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "❌ Configuration file .env not found"
    echo "Please copy .env.example to .env and configure your settings"
    exit 1
fi

# Start the application
echo "✅ Starting application..."
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
EOF

    chmod +x start.sh
    print_success "Startup script created (start.sh)"
}

# Main setup function
main() {
    print_status "Starting setup process..."
    
    check_permissions
    check_requirements
    setup_venv
    install_dependencies
    setup_config
    setup_database
    setup_ai_model
    test_installation
    setup_docker
    create_startup_script
    
    echo ""
    print_success "🎉 Setup completed successfully!"
    echo ""
    echo "Next steps:"
    echo "1. Edit .env file with your JIRA and email settings"
    echo "2. Run: ./start.sh (or 'source venv/bin/activate && python -m uvicorn app.main:app --reload')"
    echo "3. Access API documentation at: http://localhost:8000/docs"
    echo ""
    echo "For Docker deployment:"
    echo "1. Edit .env file with your settings"
    echo "2. Run: docker-compose up -d"
    echo ""
    print_status "Happy coding! 🚀"
}

# Run main function
main "$@"