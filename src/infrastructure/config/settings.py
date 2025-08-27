"""
Configuration management for JIRA Resource Allocation System
Handles environment variables, API keys, and system settings
"""

from pydantic import BaseSettings, Field, validator
from typing import Optional, List
import os
from pathlib import Path


class DatabaseSettings(BaseSettings):
    """Database configuration"""
    url: str = Field(default="postgresql://user:pass@localhost:5432/jira_allocation", env="DATABASE_URL")
    echo: bool = Field(default=False, env="DATABASE_ECHO")
    pool_size: int = Field(default=10, env="DATABASE_POOL_SIZE")
    max_overflow: int = Field(default=20, env="DATABASE_MAX_OVERFLOW")
    
    class Config:
        env_prefix = "DB_"


class JIRASettings(BaseSettings):
    """JIRA API configuration"""
    base_url: str = Field(..., env="JIRA_BASE_URL")
    api_token: str = Field(..., env="JIRA_API_TOKEN")
    username: str = Field(..., env="JIRA_USERNAME")
    project_key: Optional[str] = Field(default=None, env="JIRA_PROJECT_KEY")
    max_results: int = Field(default=500, env="JIRA_MAX_RESULTS")
    timeout: int = Field(default=30, env="JIRA_TIMEOUT")
    
    @validator('base_url')
    def validate_base_url(cls, v):
        if not v.startswith(('http://', 'https://')):
            raise ValueError('JIRA base URL must start with http:// or https://')
        return v.rstrip('/')
    
    class Config:
        env_prefix = "JIRA_"


class AIModelSettings(BaseSettings):
    """AI Model configuration for Mistral 7B"""
    model_name: str = Field(default="mistralai/Mistral-7B-Instruct-v0.2", env="AI_MODEL_NAME")
    device: str = Field(default="auto", env="AI_DEVICE")
    max_new_tokens: int = Field(default=512, env="AI_MAX_NEW_TOKENS")
    temperature: float = Field(default=0.7, env="AI_TEMPERATURE")
    do_sample: bool = Field(default=True, env="AI_DO_SAMPLE")
    quantization: bool = Field(default=True, env="AI_QUANTIZATION")
    cache_dir: str = Field(default="./models", env="AI_CACHE_DIR")
    
    @validator('temperature')
    def validate_temperature(cls, v):
        if not 0.0 <= v <= 2.0:
            raise ValueError('Temperature must be between 0.0 and 2.0')
        return v
    
    class Config:
        env_prefix = "AI_"


class EmailSettings(BaseSettings):
    """Email/SMTP configuration"""
    smtp_server: str = Field(default="smtp.office365.com", env="SMTP_SERVER")
    smtp_port: int = Field(default=587, env="SMTP_PORT")
    smtp_username: str = Field(..., env="SMTP_USERNAME")
    smtp_password: str = Field(..., env="SMTP_PASSWORD")
    use_tls: bool = Field(default=True, env="SMTP_USE_TLS")
    from_email: str = Field(..., env="FROM_EMAIL")
    from_name: str = Field(default="JIRA Resource Allocation System", env="FROM_NAME")
    
    # SendGrid fallback
    sendgrid_api_key: Optional[str] = Field(default=None, env="SENDGRID_API_KEY")
    
    class Config:
        env_prefix = "EMAIL_"


class MCPServerSettings(BaseSettings):
    """MCP Server configuration"""
    jira_server_enabled: bool = Field(default=True, env="MCP_JIRA_SERVER_ENABLED")
    jira_server_host: str = Field(default="localhost", env="MCP_JIRA_SERVER_HOST")
    jira_server_port: int = Field(default=8001, env="MCP_JIRA_SERVER_PORT")
    jira_server_protocol: str = Field(default="http", env="MCP_JIRA_SERVER_PROTOCOL")
    
    # Connection pooling
    max_connections: int = Field(default=10, env="MCP_MAX_CONNECTIONS")
    connection_timeout: int = Field(default=30, env="MCP_CONNECTION_TIMEOUT")
    retry_attempts: int = Field(default=3, env="MCP_RETRY_ATTEMPTS")
    retry_delay: float = Field(default=1.0, env="MCP_RETRY_DELAY")
    
    # Protocol version
    protocol_version: str = Field(default="2024-11-05", env="MCP_PROTOCOL_VERSION")
    
    @property
    def jira_server_url(self) -> str:
        """Get full JIRA MCP server URL"""
        return f"{self.jira_server_protocol}://{self.jira_server_host}:{self.jira_server_port}"
    
    @validator('jira_server_protocol')
    def validate_protocol(cls, v):
        if v not in ['http', 'https']:
            raise ValueError('MCP server protocol must be http or https')
        return v
    
    class Config:
        env_prefix = "MCP_"
class SystemSettings(BaseSettings):
    """System-wide configuration"""
    debug: bool = Field(default=False, env="DEBUG")
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    analysis_interval: int = Field(default=3600, env="ANALYSIS_INTERVAL")  # seconds
    max_concurrent_analyses: int = Field(default=5, env="MAX_CONCURRENT_ANALYSES")
    response_timeout: int = Field(default=5, env="RESPONSE_TIMEOUT")  # PRD requirement: <5s
    
    # JIRA MCP Server preference
    use_jira_mcp_server: bool = Field(default=True, env="USE_JIRA_MCP_SERVER")
    
    # LlamaIndex RAG Enhancement
    use_llamaindex: bool = Field(default=False, env="USE_LLAMAINDEX")
    vector_store_path: str = Field(default="./data/chroma_db", env="VECTOR_STORE_PATH")
    embedding_model: str = Field(default="sentence-transformers/all-MiniLM-L6-v2", env="EMBEDDING_MODEL")
    chunk_size: int = Field(default=512, env="CHUNK_SIZE")
    chunk_overlap: int = Field(default=50, env="CHUNK_OVERLAP")
    similarity_top_k: int = Field(default=5, env="SIMILARITY_TOP_K")
    
    # Security
    secret_key: str = Field(default="your-secret-key-change-in-production", env="SECRET_KEY")
    algorithm: str = Field(default="HS256", env="ALGORITHM")
    access_token_expire_minutes: int = Field(default=30, env="ACCESS_TOKEN_EXPIRE_MINUTES")
    
    @validator('log_level')
    def validate_log_level(cls, v):
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if v.upper() not in valid_levels:
            raise ValueError(f'Log level must be one of {valid_levels}')
        return v.upper()


class Settings(BaseSettings):
    """Main settings combining all configurations"""
    database: DatabaseSettings = DatabaseSettings()
    jira: JIRASettings = JIRASettings()
    ai_model: AIModelSettings = AIModelSettings()
    email: EmailSettings = EmailSettings()
    mcp_server: MCPServerSettings = MCPServerSettings()
    system: SystemSettings = SystemSettings()
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Global settings instance
settings = Settings()