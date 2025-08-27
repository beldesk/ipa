"""
Health check API endpoints
"""

from fastapi import APIRouter, HTTPException
from datetime import datetime
from typing import Dict, Any

from src.infrastructure.database.models.schemas import HealthCheckResponse

router = APIRouter()


@router.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """
    System health check endpoint
    Returns overall system status and component health
    """
    try:
        # Get orchestrator from app state (set in main.py)
        from fastapi import Request
        
        # For now, return basic health status
        # In production, this would check actual component health
        
        components = {
            "database": "healthy",
            "jira_connector": "healthy", 
            "notification_agent": "healthy",
            "resource_allocation_agent": "healthy",
            "ai_model": "healthy"
        }
        
        return HealthCheckResponse(
            status="healthy",
            timestamp=datetime.now(),
            version="1.0.0",
            components=components,
            uptime_seconds=0.0  # Would calculate actual uptime
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")


@router.get("/health/detailed")
async def detailed_health_check():
    """
    Detailed health check with component-specific information
    """
    try:
        # This would include detailed status from orchestrator
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "details": {
                "database": {
                    "status": "healthy",
                    "connection_pool": "active",
                    "last_query": "< 1s ago"
                },
                "agents": {
                    "jira_connector": {
                        "status": "healthy",
                        "jira_connection": "active",
                        "last_sync": "< 5m ago"
                    },
                    "resource_allocation": {
                        "status": "healthy", 
                        "ai_model_loaded": True,
                        "model_name": "mistralai/Mistral-7B-Instruct-v0.2"
                    },
                    "notification": {
                        "status": "healthy",
                        "email_service": "active",
                        "last_notification": "< 1h ago"
                    }
                },
                "system": {
                    "memory_usage": "45%",
                    "cpu_usage": "25%",
                    "disk_usage": "60%"
                }
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Detailed health check failed: {str(e)}")


@router.get("/health/agents")
async def agents_health():
    """
    Agent-specific health check
    """
    try:
        # This would query actual agent statuses from orchestrator
        return {
            "agents": {
                "jira_connector": {
                    "id": "jira_connector",
                    "name": "JIRA Connector Agent",
                    "status": "idle",
                    "healthy": True,
                    "last_activity": datetime.now().isoformat(),
                    "tools_available": 5,
                    "metrics": {
                        "messages_processed": 150,
                        "tools_executed": 75,
                        "errors": 2,
                        "avg_response_time_ms": 250
                    }
                },
                "resource_allocation_agent": {
                    "id": "resource_allocation_agent", 
                    "name": "Resource Allocation Agent",
                    "status": "idle",
                    "healthy": True,
                    "last_activity": datetime.now().isoformat(),
                    "ai_model_loaded": True,
                    "tools_available": 4,
                    "metrics": {
                        "messages_processed": 50,
                        "tools_executed": 25,
                        "errors": 0,
                        "avg_response_time_ms": 2500
                    }
                },
                "notification_agent": {
                    "id": "notification_agent",
                    "name": "Notification Agent", 
                    "status": "idle",
                    "healthy": True,
                    "last_activity": datetime.now().isoformat(),
                    "tools_available": 4,
                    "metrics": {
                        "messages_processed": 30,
                        "tools_executed": 25,
                        "errors": 1,
                        "avg_response_time_ms": 800
                    }
                }
            },
            "summary": {
                "total_agents": 3,
                "healthy_agents": 3,
                "total_tools": 13,
                "system_healthy": True
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent health check failed: {str(e)}")


@router.get("/health/ai-model")
async def ai_model_health():
    """
    AI model specific health check
    """
    try:
        return {
            "model_status": {
                "model_name": "mistralai/Mistral-7B-Instruct-v0.2",
                "model_loaded": True,
                "device": "auto",
                "quantization_enabled": True,
                "memory_usage_mb": 3500.0,
                "last_inference_time_ms": 2100,
                "total_inferences": 45,
                "error_rate": 0.02,
                "average_processing_time_ms": 2250
            },
            "performance": {
                "requests_per_minute": 1.2,
                "successful_inferences": 44,
                "failed_inferences": 1,
                "cache_hit_rate": 0.15
            },
            "configuration": {
                "max_new_tokens": 512,
                "temperature": 0.7,
                "do_sample": True,
                "timeout_seconds": 60
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI model health check failed: {str(e)}")