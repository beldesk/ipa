"""
Logging configuration for the JIRA Resource Allocation System
"""

import sys
from loguru import logger
from pathlib import Path

from src.infrastructure.config.settings import settings


def setup_logging():
    """Configure loguru logging for the application"""
    
    # Remove default handler
    logger.remove()
    
    # Create logs directory
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # Console handler with colors
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level=settings.system.log_level,
        colorize=True
    )
    
    # File handler for all logs
    logger.add(
        log_dir / "jira_allocation.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level="DEBUG",
        rotation="1 day",
        retention="30 days",
        compression="gz"
    )
    
    # Error file handler
    logger.add(
        log_dir / "errors.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level="ERROR",
        rotation="1 week",
        retention="12 weeks"
    )
    
    # Agent-specific log files
    logger.add(
        log_dir / "agents.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {extra[agent_name]} | {message}",
        level="INFO",
        filter=lambda record: "agent_name" in record["extra"],
        rotation="1 day",
        retention="7 days"
    )
    
    # AI model specific logs
    logger.add(
        log_dir / "ai_model.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {message}",
        level="INFO",
        filter=lambda record: "ai_model" in record.get("extra", {}),
        rotation="1 day",
        retention="7 days"
    )
    
    logger.info("Logging configuration initialized")


def get_agent_logger(agent_name: str):
    """Get logger with agent context"""
    return logger.bind(agent_name=agent_name)


def get_ai_logger():
    """Get logger for AI model operations"""
    return logger.bind(ai_model=True)