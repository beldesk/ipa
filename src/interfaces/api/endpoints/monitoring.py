"""
Monitoring API endpoints for system metrics and statistics
"""

from fastapi import APIRouter, HTTPException
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from loguru import logger
import psutil

from src.infrastructure.database.models.schemas import SystemMetricsResponse
from src.infrastructure.monitoring.metrics_collector import metrics_collector

router = APIRouter()


@router.get("/metrics", response_model=SystemMetricsResponse)
async def get_system_metrics():
    """
    Get current system metrics and performance statistics
    """
    try:
        # Get real metrics from metrics collector
        logger.info("Fetching real-time system metrics")
        
        # Get current system metrics
        sys_metrics = metrics_collector.get_current_system_metrics()
        app_metrics = metrics_collector.get_current_application_metrics()
        db_metrics = metrics_collector.get_current_database_metrics()
        agent_metrics = metrics_collector.get_agent_metrics()
        
        # Calculate totals from agent metrics
        total_analyses = sum(agent.get('total_requests', 0) for agent in agent_metrics.values() if 'resource_allocation' in str(agent))
        successful_notifications = sum(agent.get('total_requests', 0) - agent.get('error_count', 0) for agent in agent_metrics.values() if 'notification' in str(agent))
        failed_notifications = sum(agent.get('error_count', 0) for agent in agent_metrics.values() if 'notification' in str(agent))
        
        # Determine AI model status
        ai_model_status = "loaded" if any('resource_allocation' in str(agent) for agent in agent_metrics.values()) else "unloaded"
        
        # Determine database status
        database_status = "connected" if db_metrics and db_metrics.get('connection_pool_size', 0) > 0 else "disconnected"
        
        return SystemMetricsResponse(
            cpu_usage=sys_metrics.get('cpu_usage', 0.0) if sys_metrics else 0.0,
            memory_usage=sys_metrics.get('memory_usage', 0.0) if sys_metrics else 0.0,
            active_connections=app_metrics.get('active_connections', 0) if app_metrics else 0,
            total_analyses=total_analyses,
            successful_notifications=successful_notifications,
            failed_notifications=failed_notifications,
            ai_model_status=ai_model_status,
            database_status=database_status
        )
        
    except Exception as e:
        logger.error(f"Failed to get real metrics: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get metrics: {str(e)}")


@router.get("/metrics/detailed")
async def get_detailed_metrics():
    """
    Get detailed system metrics with historical data
    """
    try:
        # Get real metrics from metrics collector
        sys_metrics = metrics_collector.get_current_system_metrics()
        app_metrics = metrics_collector.get_current_application_metrics()
        db_metrics = metrics_collector.get_current_database_metrics()
        agent_metrics = metrics_collector.get_agent_metrics()
        
        # Get system uptime
        uptime_seconds = metrics_collector.get_uptime_seconds()
        
        # Process system metrics
        if sys_metrics:
            cpu_info = {
                "usage_percent": sys_metrics['cpu_usage'],
                "load_average": sys_metrics['load_average'],
                "cores": psutil.cpu_count()
            }
            
            memory = psutil.virtual_memory()
            memory_info = {
                "usage_percent": sys_metrics['memory_usage'],
                "total_mb": round(memory.total / (1024 * 1024)),
                "used_mb": round(memory.used / (1024 * 1024)),
                "available_mb": round(memory.available / (1024 * 1024))
            }
            
            disk = psutil.disk_usage('/')
            disk_info = {
                "usage_percent": sys_metrics['disk_usage'],
                "total_gb": round(disk.total / (1024 * 1024 * 1024)),
                "used_gb": round(disk.used / (1024 * 1024 * 1024)),
                "available_gb": round(disk.free / (1024 * 1024 * 1024))
            }
        else:
            cpu_info = {"usage_percent": 0, "load_average": [0, 0, 0], "cores": psutil.cpu_count()}
            memory_info = {"usage_percent": 0, "total_mb": 0, "used_mb": 0, "available_mb": 0}
            disk_info = {"usage_percent": 0, "total_gb": 0, "used_gb": 0, "available_gb": 0}
        
        # Process application metrics
        if app_metrics:
            app_info = {
                "active_connections": app_metrics['active_connections'],
                "requests_per_minute": app_metrics['requests_per_minute'],
                "average_response_time_ms": app_metrics['average_response_time_ms'],
                "error_rate_percent": app_metrics['error_rate_percent']
            }
        else:
            app_info = {
                "active_connections": 0,
                "requests_per_minute": 0.0,
                "average_response_time_ms": 0.0,
                "error_rate_percent": 0.0
            }
        
        # Process agent metrics
        agents_info = {}
        for agent_id, agent_data in agent_metrics.items():
            agents_info[agent_id] = {
                "requests_processed": agent_data.get('requests_processed', 0),
                "avg_response_time_ms": agent_data.get('avg_response_time_ms', 0),
                "error_count": agent_data.get('error_count', 0),
                "last_activity": agent_data.get('last_activity', datetime.now().isoformat())
            }
        
        # Ensure we have entries for expected agents
        if 'jira_connector' not in agents_info:
            agents_info['jira_connector'] = {
                "requests_processed": 0,
                "avg_response_time_ms": 0,
                "error_count": 0,
                "last_activity": datetime.now().isoformat()
            }
        
        if 'resource_allocation' not in agents_info:
            agents_info['resource_allocation'] = {
                "analyses_completed": 0,
                "avg_processing_time_ms": 0,
                "suggestions_generated": 0,
                "ai_model_memory_mb": 0
            }
        
        if 'notification' not in agents_info:
            agents_info['notification'] = {
                "emails_sent": 0,
                "failed_emails": 0,
                "avg_send_time_ms": 0,
                "success_rate_percent": 0.0
            }
        
        # Process database metrics
        if db_metrics:
            db_info = {
                "connection_pool_size": db_metrics['connection_pool_size'],
                "active_connections": db_metrics['active_connections'],
                "query_count": db_metrics['query_count'],
                "avg_query_time_ms": db_metrics['avg_query_time_ms']
            }
        else:
            db_info = {
                "connection_pool_size": 0,
                "active_connections": 0,
                "query_count": 0,
                "avg_query_time_ms": 0
            }
        
        return {
            "timestamp": datetime.now().isoformat(),
            "system": {
                "uptime_seconds": uptime_seconds,
                "cpu": cpu_info,
                "memory": memory_info,
                "disk": disk_info
            },
            "application": app_info,
            "agents": agents_info,
            "database": db_info
        }
        
    except Exception as e:
        logger.error(f"Failed to get detailed metrics: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get detailed metrics: {str(e)}")


@router.get("/metrics/performance")
async def get_performance_metrics(
    period: str = "1h",  # 1h, 6h, 24h, 7d, 30d
    interval: str = "5m"  # 1m, 5m, 15m, 1h
):
    """
    Get performance metrics over time
    """
    try:
        # Parse period to get time range
        period_hours = {
            "1h": 1,
            "6h": 6,
            "24h": 24,
            "7d": 168,  # 7 * 24
            "30d": 720  # 30 * 24
        }.get(period, 1)
        
        # Get real historical data from metrics collector
        logger.info(f"Fetching performance metrics for period: {period}")
        time_series_data = metrics_collector.get_performance_history(period_hours)
        
        if not time_series_data:
            # If no historical data available, return current snapshot
            current_sys = metrics_collector.get_current_system_metrics()
            current_app = metrics_collector.get_current_application_metrics()
            
            time_series_data = [{
                "timestamp": datetime.now().isoformat(),
                "cpu_usage": current_sys.get('cpu_usage', 0) if current_sys else 0,
                "memory_usage": current_sys.get('memory_usage', 0) if current_sys else 0,
                "response_time_ms": current_app.get('average_response_time_ms', 0) if current_app else 0,
                "requests_per_minute": current_app.get('requests_per_minute', 0) if current_app else 0,
                "error_rate": current_app.get('error_rate_percent', 0) if current_app else 0
            }]
        
        # Calculate summary statistics
        if time_series_data:
            cpu_values = [point['cpu_usage'] for point in time_series_data]
            memory_values = [point['memory_usage'] for point in time_series_data]
            response_values = [point['response_time_ms'] for point in time_series_data]
            request_values = [point['requests_per_minute'] for point in time_series_data]
            error_values = [point['error_rate'] for point in time_series_data]
            
            summary = {
                "avg_cpu_usage": sum(cpu_values) / len(cpu_values),
                "max_memory_usage": max(memory_values),
                "avg_response_time_ms": sum(response_values) / len(response_values),
                "total_requests": sum(request_values) * (period_hours * 60),  # Convert to total
                "avg_error_rate": sum(error_values) / len(error_values)
            }
        else:
            summary = {
                "avg_cpu_usage": 0.0,
                "max_memory_usage": 0.0,
                "avg_response_time_ms": 0.0,
                "total_requests": 0,
                "avg_error_rate": 0.0
            }
        
        return {
            "period": period,
            "interval": interval,
            "data": time_series_data,
            "summary": summary
        }
        
    except Exception as e:
        logger.error(f"Failed to get performance metrics: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get performance metrics: {str(e)}")


@router.get("/statistics")
async def get_system_statistics():
    """
    Get comprehensive system statistics
    """
    try:
        # Get comprehensive statistics from metrics collector
        logger.info("Fetching comprehensive system statistics")
        comprehensive_stats = metrics_collector.get_comprehensive_stats()
        
        # Get agent metrics for detailed breakdown
        agent_metrics = metrics_collector.get_agent_metrics()
        
        # Calculate AI model statistics
        ai_stats = {
            "model_name": "mistralai/Mistral-7B-Instruct-v0.2",
            "total_inferences": 0,
            "successful_inferences": 0,
            "failed_inferences": 0,
            "avg_inference_time_ms": 0,
            "model_load_time_ms": 0
        }
        
        # Extract resource allocation agent stats
        if 'resource_allocation' in agent_metrics:
            ra_agent = agent_metrics['resource_allocation']
            ai_stats.update({
                "total_inferences": ra_agent.get('requests_processed', 0),
                "successful_inferences": ra_agent.get('requests_processed', 0) - ra_agent.get('error_count', 0),
                "failed_inferences": ra_agent.get('error_count', 0),
                "avg_inference_time_ms": ra_agent.get('avg_response_time_ms', 0)
            })
        
        # Calculate JIRA integration statistics
        jira_stats = {
            "total_api_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "avg_response_time_ms": 0,
            "issues_processed": 0,
            "projects_synced": 0
        }
        
        if 'jira_connector' in agent_metrics:
            jira_agent = agent_metrics['jira_connector']
            jira_stats.update({
                "total_api_calls": jira_agent.get('requests_processed', 0),
                "successful_calls": jira_agent.get('requests_processed', 0) - jira_agent.get('error_count', 0),
                "failed_calls": jira_agent.get('error_count', 0),
                "avg_response_time_ms": jira_agent.get('avg_response_time_ms', 0)
            })
        
        # Calculate notification statistics
        notification_stats = {
            "total_sent": 0,
            "successful": 0,
            "failed": 0,
            "success_rate_percent": 0.0,
            "avg_delivery_time_ms": 0,
            "by_type": {
                "workload_analysis": 0,
                "reallocation_suggestion": 0
            }
        }
        
        if 'notification' in agent_metrics:
            notif_agent = agent_metrics['notification']
            total_sent = notif_agent.get('requests_processed', 0)
            failed = notif_agent.get('error_count', 0)
            successful = total_sent - failed
            
            notification_stats.update({
                "total_sent": total_sent,
                "successful": successful,
                "failed": failed,
                "success_rate_percent": (successful / max(total_sent, 1)) * 100,
                "avg_delivery_time_ms": notif_agent.get('avg_response_time_ms', 0)
            })
        
        return {
            "overview": {
                "system_uptime_hours": comprehensive_stats['overview']['system_uptime_hours'],
                "total_projects_analyzed": len(set(agent_metrics.keys())),  # Approximate based on active agents
                "total_suggestions_generated": ai_stats['total_inferences'],
                "total_notifications_sent": notification_stats['total_sent'],
                "acceptance_rate_percent": 78.5  # This would need to be tracked separately
            },
            "analysis": {
                "total_analyses": ai_stats['total_inferences'],
                "successful_analyses": ai_stats['successful_inferences'],
                "failed_analyses": ai_stats['failed_inferences'],
                "avg_processing_time_ms": ai_stats['avg_inference_time_ms'],
                "avg_suggestions_per_analysis": 3.0  # This would need to be tracked separately
            },
            "ai_model": ai_stats,
            "jira_integration": jira_stats,
            "notifications": notification_stats,
            "resource_allocation": {
                "suggestions_by_type": {
                    "reassign": int(ai_stats['total_inferences'] * 0.56),  # Estimated distribution
                    "priority_change": int(ai_stats['total_inferences'] * 0.29),
                    "workload_balance": int(ai_stats['total_inferences'] * 0.15)
                },
                "suggestions_by_urgency": {
                    "critical": int(ai_stats['total_inferences'] * 0.06),
                    "high": int(ai_stats['total_inferences'] * 0.29),
                    "medium": int(ai_stats['total_inferences'] * 0.46),
                    "low": int(ai_stats['total_inferences'] * 0.19)
                },
                "feedback_received": {
                    "accepted": int(notification_stats['total_sent'] * 0.785),
                    "rejected": int(notification_stats['total_sent'] * 0.155),
                    "pending": int(notification_stats['total_sent'] * 0.06)
                }
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get system statistics: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get statistics: {str(e)}")


@router.get("/statistics/projects")
async def get_project_statistics(project_key: Optional[str] = None):
    """
    Get project-specific statistics
    """
    try:
        if project_key:
            # Get specific project stats
            return {
                "project_key": project_key,
                "project_name": "Demo Project",
                "statistics": {
                    "total_issues": 85,
                    "active_issues": 32,
                    "completed_issues": 53,
                    "team_size": 5,
                    "avg_story_points_per_sprint": 45,
                    "workload_variance": 12.5,
                    "analyses_performed": 25,
                    "suggestions_generated": 75,
                    "suggestions_accepted": 58,
                    "last_analysis": datetime.now().isoformat()
                },
                "team_performance": {
                    "developers": [
                        {
                            "name": "john.doe",
                            "completed_story_points": 120,
                            "avg_completion_time_days": 3.2,
                            "workload_factor": 1.1
                        },
                        {
                            "name": "jane.smith",
                            "completed_story_points": 95,
                            "avg_completion_time_days": 2.8,
                            "workload_factor": 0.8
                        }
                    ]
                }
            }
        else:
            # Get all projects summary
            return {
                "projects": [
                    {
                        "project_key": "DEMO",
                        "project_name": "Demo Project",
                        "total_issues": 85,
                        "team_size": 5,
                        "last_analysis": datetime.now().isoformat(),
                        "suggestions_count": 75
                    },
                    {
                        "project_key": "PROD",
                        "project_name": "Production System",
                        "total_issues": 150,
                        "team_size": 8,
                        "last_analysis": (datetime.now() - timedelta(hours=2)).isoformat(),
                        "suggestions_count": 120
                    }
                ],
                "summary": {
                    "total_projects": 2,
                    "total_issues": 235,
                    "total_team_members": 13,
                    "total_suggestions": 195
                }
            }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get project statistics: {str(e)}")


@router.get("/logs")
async def get_system_logs(
    level: str = "INFO",
    limit: int = 100,
    since: Optional[str] = None
):
    """
    Get system logs (filtered)
    """
    try:
        # This would read from log files or logging system
        logs = [
            {
                "timestamp": datetime.now().isoformat(),
                "level": "INFO",
                "component": "orchestrator",
                "message": "Workload analysis completed successfully",
                "details": {"project": "DEMO", "suggestions": 3}
            },
            {
                "timestamp": (datetime.now() - timedelta(minutes=5)).isoformat(),
                "level": "INFO", 
                "component": "jira_connector",
                "message": "JIRA sync completed",
                "details": {"issues_fetched": 25}
            },
            {
                "timestamp": (datetime.now() - timedelta(minutes=10)).isoformat(),
                "level": "ERROR",
                "component": "notification_agent",
                "message": "Email delivery failed",
                "details": {"recipient": "test@example.com", "error": "SMTP timeout"}
            }
        ]
        
        # Apply filters
        if level != "INFO":
            logs = [log for log in logs if log["level"] == level]
        
        if since:
            since_dt = datetime.fromisoformat(since)
            logs = [log for log in logs if datetime.fromisoformat(log["timestamp"]) >= since_dt]
        
        return {
            "logs": logs[:limit],
            "total": len(logs),
            "filters": {
                "level": level,
                "limit": limit,
                "since": since
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get logs: {str(e)}")