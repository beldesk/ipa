# 🏗️ JIRA Resource Allocation System - Project Architecture

## 📁 **Reorganized Project Structure**

```
d:\Contirvya-Projects\ipa\
├── 📄 README.md                                    # Main project documentation
├── 📄 requirements.txt                             # Python dependencies
│
├── 📁 src/                                         # Source code (renamed from 'app')
│   ├── 📄 __init__.py                              # Main package initialization
│   ├── 📄 main.py                                  # FastAPI application entry point
│   │
│   ├── 📁 core/                                    # Core system components
│   │   ├── 📄 __init__.py                          # Core package initialization
│   │   │
│   │   ├── 📁 agents/                              # AI Agent implementations
│   │   │   ├── 📄 __init__.py
│   │   │   ├── 📁 base/                            # Base agent classes and MCP protocol
│   │   │   │   ├── 📄 agent_base.py                # Base agent implementation
│   │   │   │   ├── 📄 mcp_protocol.py              # Model Context Protocol
│   │   │   │   └── 📄 __init__.py
│   │   │   ├── 📁 jira_connector/                  # JIRA integration agent
│   │   │   │   ├── 📄 agent.py                     # JIRA connector agent
│   │   │   │   ├── 📄 models.py                    # JIRA data models
│   │   │   │   └── 📄 __init__.py
│   │   │   ├── 📁 resource_allocation/             # AI-powered resource allocation
│   │   │   │   ├── 📄 agent.py                     # Resource allocation agent
│   │   │   │   ├── 📄 decision_engine.py           # Decision making logic
│   │   │   │   ├── 📄 llm_interface.py             # Mistral 7B LLM interface
│   │   │   │   └── 📄 __init__.py
│   │   │   └── 📁 notification/                    # Notification handling
│   │   │       ├── 📄 agent.py                     # Notification agent (references templates)
│   │   │       └── 📄 __init__.py
│   │   │
│   │   ├── 📁 orchestration/                       # System orchestration
│   │   │   ├── 📄 __init__.py
│   │   │   └── 📄 orchestrator.py                  # Main system orchestrator
│   │   │
│   │   ├── 📁 protocols/                           # Communication protocols
│   │   │   ├── 📄 __init__.py
│   │   │   └── 📁 mcp/                             # Model Context Protocol servers
│   │   │       ├── 📄 __init__.py
│   │   │       └── 📁 jira/                        # JIRA MCP server
│   │   │           ├── 📄 client.py                # MCP client
│   │   │           ├── 📄 server.py                # MCP server
│   │   │           └── 📄 __init__.py
│   │   │
│   │   └── 📁 ai/                                  # AI/ML components
│   │       ├── 📄 __init__.py
│   │       └── 📄 llamaindex_orchestrator.py       # LlamaIndex RAG orchestrator
│   │
│   ├── 📁 infrastructure/                          # Infrastructure concerns
│   │   ├── 📄 __init__.py                          # Infrastructure package initialization
│   │   │
│   │   ├── 📁 database/                            # Database models and configuration
│   │   │   ├── 📄 __init__.py
│   │   │   └── 📁 models/                          # Database models
│   │   │       ├── 📄 database.py                  # Database models
│   │   │       ├── 📄 schemas.py                   # Pydantic schemas
│   │   │       └── 📄 __init__.py
│   │   │
│   │   ├── 📁 monitoring/                          # Metrics and observability
│   │   │   ├── 📄 __init__.py
│   │   │   └── 📄 metrics_collector.py             # Real-time metrics collection
│   │   │
│   │   ├── 📁 notifications/                       # Email and notification services
│   │   │   ├── 📄 __init__.py
│   │   │   ├── 📄 email_service.py                 # Email delivery service
│   │   │   └── 📁 templates/                       # Email templates
│   │   │       ├── 📄 __init__.py
│   │   │       ├── 📄 email_templates.py           # 7 professional email templates
│   │   │       ├── 📄 template_examples.py         # Template usage examples
│   │   │       └── 📄 README.md                    # Template documentation
│   │   │
│   │   └── 📁 config/                              # Configuration management
│   │       ├── 📄 __init__.py
│   │       ├── 📄 database.py                      # Database configuration
│   │       └── 📄 settings.py                      # Application settings
│   │
│   ├── 📁 interfaces/                              # External interfaces
│   │   ├── 📄 __init__.py                          # Interfaces package initialization
│   │   │
│   │   ├── 📁 api/                                 # REST API endpoints
│   │   │   ├── 📄 __init__.py
│   │   │   └── 📁 endpoints/                       # API endpoint modules
│   │   │       ├── 📄 __init__.py
│   │   │       ├── 📄 agents.py                    # Agent management endpoints
│   │   │       ├── 📄 health.py                    # Health check endpoints
│   │   │       └── 📄 monitoring.py                # Monitoring and metrics endpoints
│   │   │
│   │   ├── 📁 cli/                                 # Command line interfaces
│   │   │   └── 📄 __init__.py
│   │   │
│   │   └── 📁 webhooks/                            # Webhook handlers
│   │       └── 📄 __init__.py
│   │
│   └── 📁 shared/                                  # Shared utilities
│       ├── 📄 __init__.py                          # Shared package initialization
│       │
│       ├── 📁 utils/                               # Common utilities
│       │   ├── 📄 __init__.py
│       │   └── 📄 logger.py                        # Logging configuration
│       │
│       ├── 📁 types/                               # Type definitions
│       │   └── 📄 __init__.py
│       │
│       └── 📁 constants/                           # System constants
│           └── 📄 __init__.py
│
├── 📁 tests/                                       # All test files
│   ├── 📁 unit/                                    # Unit tests
│   │   ├── 📄 test_email_templates.py              # Email template validation
│   │   └── 📄 validate_mcp_syntax.py               # MCP syntax validation
│   │
│   ├── 📁 integration/                             # Integration tests
│   │   └── 📄 test_mcp_integration.py              # MCP integration tests
│   │
│   ├── 📁 e2e/                                     # End-to-end tests
│   │   └── 📄 __init__.py
│   │
│   └── 📁 fixtures/                                # Test data and fixtures
│       └── 📄 __init__.py
│
├── 📁 docs/                                        # Documentation
│   ├── 📁 architecture/                            # Architecture documentation
│   │   ├── 📄 PROJECT_ARCHITECTURE.md              # System architecture guide
│   │   ├── 📄 WORKFLOW_DOCUMENTATION.md            # Detailed workflows
│   │   └── 📄 PROJECT_ROBUSTNESS_REPORT.md         # Code quality assessment
│   │
│   ├── 📁 api/                                     # API documentation
│   │   └── 📄 JIRA_MCP_SERVER.md                   # MCP server documentation
│   │
│   ├── 📁 deployment/                              # Deployment guides
│   │   └── 📄 __init__.py
│   │
│   └── 📁 user/                                    # User guides
│       ├── 📄 BRD.md                               # Business Requirements Document
│       └── 📄 LLAMAINDEX_GUIDE.md                  # LlamaIndex integration guide
│
├── 📁 scripts/                                     # Utility scripts
│   ├── 📁 deployment/                              # Deployment scripts
│   │   └── 📄 setup.sh                             # Unix setup script
│   │
│   ├── 📁 development/                             # Development tools
│   │   └── 📄 __init__.py
│   │
│   └── 📁 maintenance/                             # Maintenance scripts
│       └── 📄 __init__.py
│
├── 📁 configs/                                     # Configuration files
│   ├── 📁 environments/                            # Environment-specific configs
│   │   └── 📄 .env.example                         # Environment template
│   │
│   ├── 📁 docker/                                  # Docker configurations
│   │   └── 📄 Dockerfile                           # Docker build configuration
│   │
│   └── 📁 templates/                               # Configuration templates
│       └── 📄 __init__.py
│
├── 📁 tools/                                       # Development tools and utilities
│   └── 📄 __init__.py
```

## 🔄 **Migration Benefits**

### **1. Improved Organization**
- **Clear separation of concerns** with distinct directories for core, infrastructure, interfaces, and shared components
- **Better discoverability** of components based on their function
- **Easier navigation** for developers new to the project

### **2. Scalability**
- **Modular architecture** allows for easy addition of new components
- **Clear boundaries** between different system layers
- **Extensible structure** for future features and integrations

### **3. Maintainability**
- **Logical grouping** of related functionality
- **Easier testing** with organized test structure
- **Clear documentation** hierarchy
- **Better dependency management** with explicit module boundaries

### **4. Professional Standards**
- **Industry best practices** for Python project structure
- **Clean architecture** principles
- **Separation of business logic** from infrastructure concerns
- **Testable design** with clear module interfaces

## 🚀 **Next Steps**

1. ✅ **Update all import statements** throughout the codebase to reflect new paths
2. ✅ **Remove legacy app/ directory** after confirming all files are migrated
3. **Update configuration files** (Docker, requirements, etc.) to use new structure
4. **Update CI/CD pipelines** to work with new structure
5. **Add module-specific documentation** as needed

## 📋 **Import Path Changes**

### **Before (Old Structure)**
```python
from app.agents.notification.agent import NotificationAgent
from app.services.orchestrator import SystemOrchestrator
from app.config.settings import settings
from app.models.schemas import WorkloadAnalysisRequest
```

### **After (New Structure)**
```python
from src.core.agents.notification.agent import NotificationAgent
from src.core.orchestration.orchestrator import SystemOrchestrator
from src.infrastructure.config.settings import settings
from src.infrastructure.database.models.schemas import WorkloadAnalysisRequest
```

---

*This structure follows modern Python project organization principles and clean architecture patterns.*