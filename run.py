#!/usr/bin/env python3
"""
JIRA Resource Allocation System - Application Runner
Entry point for the reorganized project structure
"""

import sys
import os
from pathlib import Path

# Add the src directory to Python path
project_root = Path(__file__).parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))

# Now we can import from the new structure
if __name__ == "__main__":
    import uvicorn
    from src.main import app
    
    # Run the application
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        reload=True,
        reload_dirs=[str(src_path)],
        log_level="info"
    )