"""
System Orchestrator - Coordinates all agents and manages workflows
Implements the main business logic for the JIRA Resource Allocation System
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import asyncio
from loguru import logger

from src.core.agents.base.agent_base import AgentCoordinator
from src.core.agents.base.mcp_protocol import MCPRequest, MCPResponse
from src.core.agents.jira_connector.agent import create_jira_connector_agent
from src.core.agents.notification.agent import create_notification_agent
from src.core.agents.resource_allocation.agent import create_resource_allocation_agent
from src.infrastructure.config.settings import settings
from src.infrastructure.database.models.schemas import WorkloadAnalysisRequest, WorkloadAnalysisResponse


class SystemOrchestrator:
    """
    Main orchestrator for the JIRA Resource Allocation System
    
    Coordinates between:
    - JIRA Connector Agent: Data fetching and updates
    - Resource Allocation Agent: AI-powered decision making
    - Notification Agent: Email notifications
    """
    
    def __init__(self):
        self.coordinator = AgentCoordinator()
        self.agents = {}
        self.running = False
        self.analysis_scheduler = None
        
        # System statistics
        self.system_stats = {
            "started_at": None,
            "total_analyses": 0,
            "total_suggestions": 0,
            "total_notifications": 0,
            "last_analysis": None,
            "uptime_seconds": 0
        }
        
        # Workflow tracking
        self.active_workflows = {}
        self.workflow_history = []
    
    async def initialize(self) -> bool:
        """Initialize all agents and start the system"""
        try:
            logger.info("🚀 Initializing JIRA Resource Allocation System...")
            
            # Create and initialize agents
            await self._initialize_agents()
            
            # Start coordinator
            await self.coordinator.start()
            
            # Start background tasks
            await self._start_background_tasks()
            
            self.running = True
            self.system_stats["started_at"] = datetime.now()
            
            logger.info("✅ System orchestrator initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize system orchestrator: {e}")
            return False
    
    async def shutdown(self) -> bool:
        """Shutdown all agents and cleanup"""
        try:
            logger.info("🔄 Shutting down system orchestrator...")
            
            self.running = False
            
            # Stop background tasks
            if self.analysis_scheduler:
                self.analysis_scheduler.cancel()
            
            # Stop coordinator
            await self.coordinator.stop()
            
            # Shutdown agents
            for agent in self.agents.values():
                await agent.shutdown()
            
            logger.info("✅ System orchestrator shutdown complete")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error during shutdown: {e}")
            return False
    
    async def _initialize_agents(self):
        """Initialize all system agents"""
        try:
            # Initialize JIRA Connector Agent
            logger.info("Initializing JIRA Connector Agent...")
            jira_agent = await create_jira_connector_agent()
            self.agents["jira_connector"] = jira_agent
            self.coordinator.register_agent(jira_agent)
            
            # Initialize Notification Agent
            logger.info("Initializing Notification Agent...")
            notification_agent = await create_notification_agent()
            self.agents["notification_agent"] = notification_agent
            self.coordinator.register_agent(notification_agent)
            
            # Initialize Resource Allocation Agent
            logger.info("Initializing Resource Allocation Agent...")
            allocation_agent = await create_resource_allocation_agent()
            self.agents["resource_allocation_agent"] = allocation_agent
            self.coordinator.register_agent(allocation_agent)
            
            logger.info(f"✅ All {len(self.agents)} agents initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize agents: {e}")
            raise
    
    async def _start_background_tasks(self):
        """Start background tasks for scheduled operations"""
        try:
            # Start periodic analysis if configured
            analysis_interval = settings.system.analysis_interval
            if analysis_interval > 0:
                self.analysis_scheduler = asyncio.create_task(
                    self._periodic_analysis_task(analysis_interval)
                )
                logger.info(f"Started periodic analysis task (interval: {analysis_interval}s)")
            
        except Exception as e:
            logger.error(f"Failed to start background tasks: {e}")
            raise
    
    async def _periodic_analysis_task(self, interval_seconds: int):
        """Background task for periodic workload analysis"""
        while self.running:
            try:
                await asyncio.sleep(interval_seconds)
                
                if not self.running:
                    break
                
                logger.info("🔄 Starting scheduled workload analysis...")
                
                # Get default project key or analyze all projects
                project_key = settings.jira.project_key
                if project_key:
                    await self.trigger_workload_analysis(project_key)
                else:
                    logger.warning("No default project key configured for periodic analysis")
                
            except asyncio.CancelledError:
                logger.info("Periodic analysis task cancelled")
                break
            except Exception as e:
                logger.error(f"Error in periodic analysis task: {e}")
                # Continue running despite errors
    
    # Public API Methods
    async def trigger_workload_analysis(
        self, 
        project_key: str, 
        include_completed: bool = False,
        send_notifications: bool = True
    ) -> WorkloadAnalysisResponse:
        """
        Trigger complete workload analysis workflow
        
        1. Fetch data from JIRA
        2. Analyze with AI
        3. Generate suggestions
        4. Send notifications
        """
        workflow_id = f"analysis_{datetime.now().timestamp()}"
        start_time = datetime.now()
        
        try:
            logger.info(f"🔄 Starting workload analysis workflow: {workflow_id}")
            
            # Track active workflow
            self.active_workflows[workflow_id] = {
                "project_key": project_key,
                "started_at": start_time,
                "status": "running",
                "steps_completed": 0,
                "total_steps": 4
            }
            
            # Step 1: Sync JIRA data
            logger.info("Step 1: Syncing JIRA project data...")
            await self._update_workflow_status(workflow_id, 1, "Syncing JIRA data")
            
            jira_data = await self._send_agent_message(
                "jira_connector",
                "sync_project_data",
                {"project_key": project_key}
            )
            
            # Step 2: Generate AI analysis and suggestions
            logger.info("Step 2: Generating AI-powered allocation analysis...")
            await self._update_workflow_status(workflow_id, 2, "AI analysis in progress")
            
            analysis_result = await self._send_agent_message(
                "resource_allocation_agent",
                "trigger_workload_analysis",
                {
                    "project_key": project_key,
                    "include_completed": include_completed,
                    "force_refresh": True
                }
            )
            
            # Step 3: Process suggestions and create notifications
            logger.info("Step 3: Processing suggestions...")
            await self._update_workflow_status(workflow_id, 3, "Processing suggestions")
            
            suggestions = analysis_result.get("suggestions", [])
            self.system_stats["total_suggestions"] += len(suggestions)
            
            # Step 4: Send notifications if enabled and suggestions exist
            if send_notifications and suggestions:
                logger.info("Step 4: Sending notifications...")
                await self._update_workflow_status(workflow_id, 4, "Sending notifications")
                
                await self._send_workload_analysis_notifications(
                    project_key, analysis_result, jira_data
                )
            else:
                await self._update_workflow_status(workflow_id, 4, "Notifications skipped")
            
            # Complete workflow
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            workflow_result = {
                "workflow_id": workflow_id,
                "project_key": project_key,
                "completed_at": datetime.now(),
                "processing_time_ms": processing_time,
                "suggestions_generated": len(suggestions),
                "notifications_sent": len(suggestions) if send_notifications else 0,
                "analysis_result": analysis_result
            }
            
            # Update workflow tracking
            self.active_workflows[workflow_id]["status"] = "completed"
            self.active_workflows[workflow_id]["result"] = workflow_result
            self.workflow_history.append(workflow_result)
            
            # Update system stats
            self.system_stats["total_analyses"] += 1
            self.system_stats["last_analysis"] = datetime.now()
            
            logger.info(f"✅ Workload analysis workflow completed: {workflow_id} ({processing_time}ms)")
            
            # Convert to response model
            response = WorkloadAnalysisResponse(**analysis_result)
            return response
            
        except Exception as e:
            # Mark workflow as failed
            self.active_workflows[workflow_id]["status"] = "failed"
            self.active_workflows[workflow_id]["error"] = str(e)
            
            logger.error(f"❌ Workload analysis workflow failed: {workflow_id} - {e}")
            raise
        
        finally:
            # Cleanup active workflow
            if workflow_id in self.active_workflows:
                workflow = self.active_workflows.pop(workflow_id)
                self.workflow_history.append(workflow)
    
    async def send_manual_notification(
        self,
        template_type: str,
        recipient_email: str,
        template_data: Dict[str, Any],
        recipient_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """Send manual notification"""
        
        try:
            result = await self._send_agent_message(
                "notification_agent",
                f"send_{template_type}",
                {
                    "recipient_email": recipient_email,
                    "recipient_name": recipient_name,
                    "template_data": template_data
                }
            )
            
            self.system_stats["total_notifications"] += 1
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to send manual notification: {e}")
            raise
    
    async def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""
        
        # Update uptime
        if self.system_stats["started_at"]:
            uptime = (datetime.now() - self.system_stats["started_at"]).total_seconds()
            self.system_stats["uptime_seconds"] = uptime
        
        # Get agent statuses
        agent_statuses = {}
        for agent_id, agent in self.agents.items():
            agent_statuses[agent_id] = agent.get_enhanced_status()
        
        # Get coordinator status
        coordinator_status = self.coordinator.get_coordinator_status()
        
        return {
            "system_running": self.running,
            "system_stats": self.system_stats,
            "agent_statuses": agent_statuses,
            "coordinator_status": coordinator_status,
            "active_workflows": len(self.active_workflows),
            "workflow_history_count": len(self.workflow_history)
        }
    
    async def get_workflow_status(self, workflow_id: Optional[str] = None) -> Dict[str, Any]:
        """Get workflow status"""
        
        if workflow_id:
            # Get specific workflow
            if workflow_id in self.active_workflows:
                return self.active_workflows[workflow_id]
            else:
                # Check history
                for workflow in self.workflow_history:
                    if workflow.get("workflow_id") == workflow_id:
                        return workflow
                return {"error": "Workflow not found"}
        else:
            # Get all workflows
            return {
                "active_workflows": self.active_workflows,
                "recent_history": self.workflow_history[-10:]  # Last 10 workflows
            }
    
    async def process_manager_feedback(
        self,
        allocation_id: str,
        feedback: str,
        comments: str = ""
    ) -> Dict[str, Any]:
        """Process manager feedback on allocation suggestions"""
        
        try:
            result = await self._send_agent_message(
                "resource_allocation_agent",
                "process_manager_feedback",
                {
                    "allocation_id": allocation_id,
                    "feedback": feedback,
                    "comments": comments
                }
            )
            
            # If suggestion was accepted, trigger implementation
            if feedback == "accepted":
                await self._implement_allocation_suggestion(allocation_id)
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to process manager feedback: {e}")
            raise
    
    # Helper Methods
    async def _send_agent_message(
        self,
        agent_id: str,
        method: str,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Send message to agent and get response"""
        
        if agent_id not in self.agents:
            raise ValueError(f"Agent not found: {agent_id}")
        
        agent = self.agents[agent_id]
        
        # Create MCP request
        request = MCPRequest(
            sender="orchestrator",
            recipient=agent_id,
            method=method,
            params=params,
            content={"method": method, "params": params}
        )
        
        # Send message and get response
        response = await agent.process_message(request)
        
        if response and response.success:
            return response.result or {}
        else:
            error_msg = response.error if response else "No response received"
            raise RuntimeError(f"Agent message failed: {error_msg}")
    
    async def _update_workflow_status(
        self,
        workflow_id: str,
        step: int,
        status: str
    ):
        """Update workflow progress status"""
        
        if workflow_id in self.active_workflows:
            self.active_workflows[workflow_id]["steps_completed"] = step
            self.active_workflows[workflow_id]["current_step"] = status
            self.active_workflows[workflow_id]["updated_at"] = datetime.now()
    
    async def _send_workload_analysis_notifications(
        self,
        project_key: str,
        analysis_result: Dict[str, Any],
        jira_data: Dict[str, Any]
    ):
        """Send notifications for workload analysis results"""
        
        try:
            # Determine notification recipients (would come from configuration)
            # For now, use a default manager email
            manager_email = "manager@company.com"  # This should come from config
            
            # Prepare notification data
            notification_data = {
                "project_key": project_key,
                "total_issues": analysis_result.get("total_issues", 0),
                "total_story_points": sum(
                    w.get("story_points", 0) 
                    for w in analysis_result.get("workload_distribution", {}).values()
                ),
                "team_size": len(analysis_result.get("workload_distribution", {})),
                "workload_variance": analysis_result.get("workload_variance", 0),
                "bottlenecks": analysis_result.get("bottlenecks", []),
                "underutilized": [],  # Would extract from analysis
                "recommendations": analysis_result.get("recommendations", []),
                "jira_project_url": f"{settings.jira.base_url}/projects/{project_key}",
                "analysis_details_url": f"{settings.jira.base_url}/projects/{project_key}/analysis",
                "recipient_name": "Project Manager"
            }
            
            # Send workload analysis notification
            await self._send_agent_message(
                "notification_agent",
                "send_workload_analysis",
                {
                    "recipient_email": manager_email,
                    "recipient_name": "Project Manager",
                    "template_data": notification_data
                }
            )
            
            # Send individual suggestion notifications if there are critical suggestions
            suggestions = analysis_result.get("suggestions", [])
            critical_suggestions = [
                s for s in suggestions 
                if s.get("confidence_score", 0) > 0.8
            ]
            
            for suggestion in critical_suggestions:
                suggestion_data = {
                    **suggestion,
                    "recipient_name": "Project Manager",
                    "issue_url": f"{settings.jira.base_url}/browse/{suggestion.get('task_key', '')}",
                    "accept_url": f"http://localhost:8000/api/v1/feedback/{suggestion.get('allocation_id')}/accept",
                    "reject_url": f"http://localhost:8000/api/v1/feedback/{suggestion.get('allocation_id')}/reject"
                }
                
                await self._send_agent_message(
                    "notification_agent",
                    "send_reallocation_suggestion", 
                    {
                        "recipient_email": manager_email,
                        "recipient_name": "Project Manager",
                        "template_data": suggestion_data,
                        "allocation_id": suggestion.get("allocation_id")
                    }
                )
            
            self.system_stats["total_notifications"] += 1 + len(critical_suggestions)
            
            logger.info(f"Sent {1 + len(critical_suggestions)} notifications for project {project_key}")
            
        except Exception as e:
            logger.error(f"Failed to send notifications: {e}")
            # Don't fail the entire workflow for notification errors
    
    async def _implement_allocation_suggestion(self, allocation_id: str):
        """Implement an accepted allocation suggestion"""
        
        try:
            # This would involve actually updating JIRA issues
            # For now, just log the implementation
            logger.info(f"Implementing allocation suggestion: {allocation_id}")
            
            # In a real implementation, this would:
            # 1. Get allocation details from database
            # 2. Update JIRA issue assignment
            # 3. Add comments to JIRA
            # 4. Update allocation status to "implemented"
            # 5. Send confirmation notification
            
        except Exception as e:
            logger.error(f"Failed to implement allocation suggestion {allocation_id}: {e}")


# Factory function
async def create_system_orchestrator() -> SystemOrchestrator:
    """Create and initialize system orchestrator"""
    orchestrator = SystemOrchestrator()
    
    success = await orchestrator.initialize()
    if not success:
        raise RuntimeError("Failed to initialize system orchestrator")
    
    return orchestrator