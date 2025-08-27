@echo off
REM JIRA Resource Allocation System Setup Script for Windows
REM This script helps set up the complete system with all dependencies

echo 🚀 JIRA Resource Allocation System - Windows Setup Script
echo ===========================================================

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Python not found. Please install Python 3.11+ from https://python.org
    pause
    exit /b 1
)

REM Check Python version
for /f "tokens=2" %%i in ('python --version') do set PYTHON_VERSION=%%i
echo ✅ Python %PYTHON_VERSION% found

REM Check if pip is available
pip --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ pip not found. Please install pip
    pause
    exit /b 1
)
echo ✅ pip found

REM Create virtual environment
echo 🔄 Creating virtual environment...
if not exist "venv" (
    python -m venv venv
    echo ✅ Virtual environment created
) else (
    echo ⚠️  Virtual environment already exists
)

REM Activate virtual environment
echo 🔄 Activating virtual environment...
call venv\Scripts\activate.bat

REM Upgrade pip
echo 🔄 Upgrading pip...
python -m pip install --upgrade pip

REM Install dependencies
echo 🔄 Installing dependencies...
if exist "requirements.txt" (
    pip install -r requirements.txt
    echo ✅ Dependencies installed
) else (
    echo ❌ requirements.txt not found
    pause
    exit /b 1
)

REM Setup configuration
echo 🔄 Setting up configuration...
if not exist ".env" (
    if exist ".env.example" (
        copy ".env.example" ".env"
        echo ✅ Configuration file created from template
        echo ⚠️  Please edit .env file with your settings before running the system
    ) else (
        echo ❌ .env.example not found
        pause
        exit /b 1
    )
) else (
    echo ⚠️  Configuration file .env already exists
)

REM Test installation
echo 🔄 Testing installation...
python -c "import fastapi, transformers, sqlalchemy; print('✅ All packages imported successfully')" 2>nul
if %errorlevel% neq 0 (
    echo ❌ Package import test failed
    pause
    exit /b 1
)

REM Create startup batch file
echo 🔄 Creating startup script...
echo @echo off > start.bat
echo echo 🚀 Starting JIRA Resource Allocation System... >> start.bat
echo. >> start.bat
echo REM Check if virtual environment exists >> start.bat
echo if not exist "venv" ^( >> start.bat
echo     echo ❌ Virtual environment not found. Please run setup.bat first >> start.bat
echo     pause >> start.bat
echo     exit /b 1 >> start.bat
echo ^) >> start.bat
echo. >> start.bat
echo REM Activate virtual environment >> start.bat
echo call venv\Scripts\activate.bat >> start.bat
echo. >> start.bat
echo REM Check if .env exists >> start.bat
echo if not exist ".env" ^( >> start.bat
echo     echo ❌ Configuration file .env not found >> start.bat
echo     echo Please copy .env.example to .env and configure your settings >> start.bat
echo     pause >> start.bat
echo     exit /b 1 >> start.bat
echo ^) >> start.bat
echo. >> start.bat
echo REM Start the application >> start.bat
echo echo ✅ Starting application... >> start.bat
echo python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload >> start.bat
echo pause >> start.bat

echo ✅ Startup script created (start.bat)

REM Optional: Download AI model
echo.
set /p DOWNLOAD_MODEL="Do you want to pre-download the AI model? This will download ~13GB (y/n): "
if /i "%DOWNLOAD_MODEL%"=="y" (
    echo 🔄 Downloading Mistral 7B model (this may take a while)...
    mkdir models 2>nul
    python -c "from transformers import AutoTokenizer, AutoModelForCausalLM; tokenizer = AutoTokenizer.from_pretrained('mistralai/Mistral-7B-Instruct-v0.2', cache_dir='./models'); model = AutoModelForCausalLM.from_pretrained('mistralai/Mistral-7B-Instruct-v0.2', cache_dir='./models', torch_dtype='float16', low_cpu_mem_usage=True); print('✅ Model downloaded successfully!')"
    if %errorlevel% equ 0 (
        echo ✅ AI model downloaded successfully
    ) else (
        echo ❌ Model download failed
    )
)

REM Setup complete
echo.
echo 🎉 Setup completed successfully!
echo.
echo Next steps:
echo 1. Edit .env file with your JIRA and email settings
echo 2. Run: start.bat
echo 3. Access API documentation at: http://localhost:8000/docs
echo.
echo For Docker deployment:
echo 1. Install Docker Desktop from https://docker.com
echo 2. Edit .env file with your settings  
echo 3. Run: docker-compose up -d
echo.
echo Happy coding! 🚀

pause