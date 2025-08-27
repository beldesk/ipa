"""
Notification Agent - Main agent implementation
Handles email notifications for resource allocation suggestions
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from loguru import logger

from src.core.agents.base.agent_base import BaseJIRAAgent
from src.core.agents.base.mcp_protocol import MCPTool, ToolType, AgentStatus
from src.core.agents.notification.email_service import EmailService, EmailServiceError
from src.core.agents.notification.templates.email_templates import NotificationTemplateEngine
from src.infrastructure.database.models.database import NotificationLog, NotificationStatus
from src.infrastructure.config.database import get_db
from src.infrastructure.config.settings import settings


class NotificationAgent(BaseJIRAAgent):
    """
    Notification Agent
    
    Responsibilities:
    - Send email notifications for resource allocation suggestions
    - Format notifications using templates
    - Track notification delivery status
    - Manage email retries and fallbacks
    - Log all notification activities
    """
    
    def __init__(self):
        super().__init__(
            agent_id="notification_agent",
            agent_name="Notification Agent",
            description="Handles email notifications for resource allocation system"
        )
        self.email_service = EmailService()
        self.template_engine = NotificationTemplateEngine()
        self.notification_stats = {
            "sent": 0,
            "failed": 0,
            "retries": 0
        }
    
    async def _initialize_agent_specific(self):
        """Initialize notification-specific components"""
        try:
            logger.info("Initializing Notification Agent...")
            
            # Register notification tools
            self._register_notification_tools()
            
            # Register message handlers
            self._register_message_handlers()
            
            # Test email service connection
            await self._test_email_connections()
            
            logger.info("✅ Notification Agent initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Notification Agent: {e}")
            raise
    
    async def _shutdown_agent_specific(self):
        """Shutdown notification-specific components"""
        logger.info("Shutting down Notification Agent...")
        # Any cleanup if needed
    
    def _register_notification_tools(self):
        """Register all notification tools"""
        tools = [
            MCPTool(
                name="send_email_notification",
                tool_type=ToolType.EMAIL_SENDER,
                description="Send email notification with template rendering",
                parameters={
                    "recipient_email": {"type": "string", "required": True},
                    "recipient_name": {"type": "string"},
                    "template_type": {"type": "string", "required": True},
                    "template_data": {"type": "object", "required": True},
                    "allocation_id": {"type": "string"}
                },
                timeout_seconds=30
            ),
            MCPTool(
                name="send_bulk_notifications",
                tool_type=ToolType.EMAIL_SENDER,
                description="Send multiple email notifications",
                parameters={
                    "notifications": {"type": "array", "required": True},
                    "max_concurrent": {"type": "integer", "default": 5}
                },
                timeout_seconds=120
            ),
            MCPTool(
                name="test_email_service",
                tool_type=ToolType.EMAIL_SENDER,
                description="Test email service connectivity",
                parameters={},
                timeout_seconds=15
            ),
            MCPTool(
                name="get_notification_status",
                tool_type=ToolType.DATABASE_QUERY,
                description="Get notification delivery status",
                parameters={
                    "notification_id": {"type": "string"},
                    "allocation_id": {"type": "string"}
                },
                timeout_seconds=10
            )
        ]
        
        for tool in tools:
            self.register_tool(tool)
        
        logger.info(f"Registered {len(tools)} notification tools")
    
    def _register_message_handlers(self):
        """Register message handlers for notification operations"""
        handlers = {
            "send_workload_analysis": self._handle_send_workload_analysis,
            "send_reallocation_suggestion": self._handle_send_reallocation_suggestion,
            "send_urgent_notification": self._handle_send_urgent_notification,
            "send_summary_report": self._handle_send_summary_report,
            "send_feedback_confirmation": self._handle_send_feedback_confirmation,
            "send_system_error": self._handle_send_system_error,
            "send_welcome_setup": self._handle_send_welcome_setup,
            "get_notification_stats": self._handle_get_notification_stats,
            "retry_failed_notifications": self._handle_retry_failed_notifications
        }
        
        for method, handler in handlers.items():
            self.register_message_handler(method, handler)
        
        logger.info(f"Registered {len(handlers)} message handlers")
    
    async def _execute_agent_tool(self, tool: MCPTool, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute notification-specific tools"""
        tool_name = tool.name
        
        try:
            if tool_name == "send_email_notification":
                return await self._execute_send_email_notification(params)
            elif tool_name == "send_bulk_notifications":
                return await self._execute_send_bulk_notifications(params)
            elif tool_name == "test_email_service":
                return await self._execute_test_email_service(params)
            elif tool_name == "get_notification_status":
                return await self._execute_get_notification_status(params)
            else:
                raise ValueError(f"Unknown tool: {tool_name}")
                
        except Exception as e:
            logger.error(f"Tool execution failed for {tool_name}: {e}")
            raise
    
    async def _test_email_connections(self):
        """Test email service connections during initialization"""
        try:
            logger.info("Testing email service connections...")
            
            results = await self.email_service.test_connection()
            
            smtp_working = results["smtp"]["working"]
            sendgrid_working = results["sendgrid"]["working"]
            
            if smtp_working or sendgrid_working:
                logger.info("✅ At least one email service is working")
            else:
                logger.warning("⚠️ No email services are working - notifications may fail")
                
        except Exception as e:
            logger.error(f"Email connection test failed: {e}")
            # Don't fail initialization, just warn
    
    # Tool Execution Methods
    async def _execute_send_email_notification(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute send email notification tool"""
        recipient_email = params["recipient_email"]
        recipient_name = params.get("recipient_name")
        template_type = params["template_type"]
        template_data = params["template_data"]
        allocation_id = params.get("allocation_id")
        
        try:
            # Render email template
            if template_type == "workload_analysis":
                rendered = self.template_engine.render_workload_analysis(template_data)
            elif template_type == "reallocation_suggestion":
                rendered = self.template_engine.render_reallocation_suggestion(template_data)
            elif template_type == "urgent_reallocation":
                rendered = self.template_engine.render_urgent_reallocation(template_data)
            elif template_type == "summary_report":
                rendered = self.template_engine.render_summary_report(template_data)
            elif template_type == "feedback_confirmation":
                rendered = self.template_engine.render_feedback_confirmation(template_data)
            elif template_type == "system_error":
                rendered = self.template_engine.render_system_error(template_data)
            elif template_type == "welcome_setup":
                rendered = self.template_engine.render_welcome_setup(template_data)
            else:
                raise ValueError(f"Unknown template type: {template_type}")
            
            # Create notification log entry
            notification_log = await self._create_notification_log(
                recipient_email=recipient_email,
                recipient_name=recipient_name,
                subject=rendered["subject"],
                allocation_id=allocation_id,
                template_name=template_type,
                message_body=rendered["html"]
            )
            
            # Send email
            try:
                send_result = await self.email_service.send_email(
                    to_email=recipient_email,
                    subject=rendered["subject"],
                    html_body=rendered["html"],
                    text_body=rendered["text"],
                    to_name=recipient_name
                )
                
                # Update notification log with success
                await self._update_notification_log(
                    notification_log.notification_id,
                    status=NotificationStatus.SENT,
                    sent_at=datetime.now(),
                    provider=send_result.get("provider"),
                    message_id=send_result.get("message_id")
                )
                
                self.notification_stats["sent"] += 1
                
                logger.info(f"✅ Email notification sent to {recipient_email}")
                
                return {
                    "success": True,
                    "notification_id": notification_log.notification_id,
                    "recipient": recipient_email,
                    "provider": send_result.get("provider"),
                    "message_id": send_result.get("message_id")
                }
                
            except EmailServiceError as e:
                # Update notification log with failure
                await self._update_notification_log(
                    notification_log.notification_id,
                    status=NotificationStatus.FAILED,
                    error_message=str(e)
                )
                
                self.notification_stats["failed"] += 1
                
                logger.error(f"❌ Email notification failed to {recipient_email}: {e}")
                raise
                
        except Exception as e:
            logger.error(f"Email notification preparation failed: {e}")
            raise
    
    async def _execute_send_bulk_notifications(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute bulk email notifications"""
        notifications = params["notifications"]
        max_concurrent = params.get("max_concurrent", 5)
        
        results = []
        
        for notification in notifications:
            try:
                result = await self._execute_send_email_notification(notification)
                results.append(result)
            except Exception as e:
                results.append({
                    "success": False,
                    "error": str(e),
                    "recipient": notification.get("recipient_email", "unknown")
                })
        
        successful = len([r for r in results if r.get("success", False)])
        
        return {
            "total_notifications": len(notifications),
            "successful": successful,
            "failed": len(notifications) - successful,
            "results": results
        }
    
    async def _execute_test_email_service(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute email service test"""
        return await self.email_service.test_connection()
    
    async def _execute_get_notification_status(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute get notification status"""
        notification_id = params.get("notification_id")
        allocation_id = params.get("allocation_id")
        
        db = next(get_db())
        
        try:
            query = db.query(NotificationLog)
            
            if notification_id:
                notification = query.filter(NotificationLog.notification_id == notification_id).first()
                if notification:
                    return self._notification_to_dict(notification)
                else:
                    return {"error": "Notification not found"}
            
            elif allocation_id:
                notifications = query.filter(NotificationLog.allocation_id == allocation_id).all()
                return {
                    "allocation_id": allocation_id,
                    "notifications": [self._notification_to_dict(n) for n in notifications]
                }
            
            else:
                raise ValueError("Either notification_id or allocation_id is required")
                
        finally:
            db.close()
    
    # Message Handlers
    async def _handle_send_workload_analysis(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle workload analysis notification"""
        return await self._execute_send_email_notification({
            **params,
            "template_type": "workload_analysis"
        })
    
    async def _handle_send_reallocation_suggestion(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle reallocation suggestion notification"""
        return await self._execute_send_email_notification({
            **params,
            "template_type": "reallocation_suggestion"
        })
    
    async def _handle_send_urgent_notification(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle urgent notification"""
        return await self._execute_send_email_notification({
            **params,
            "template_type": "urgent_reallocation"
        })
    
    async def _handle_send_summary_report(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle summary report notification"""
        return await self._execute_send_email_notification({
            **params,
            "template_type": "summary_report"
        })
    
    async def _handle_send_feedback_confirmation(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle feedback confirmation notification"""
        return await self._execute_send_email_notification({
            **params,
            "template_type": "feedback_confirmation"
        })
    
    async def _handle_send_system_error(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle system error notification"""
        return await self._execute_send_email_notification({
            **params,
            "template_type": "system_error"
        })
    
    async def _handle_send_welcome_setup(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle welcome/setup notification"""
        return await self._execute_send_email_notification({
            **params,
            "template_type": "welcome_setup"
        })
    
    async def _handle_get_notification_stats(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle get notification statistics"""
        return {
            "stats": self.notification_stats,
            "agent_status": self.status.value,
            "email_services": await self.email_service.test_connection()
        }
    
    async def _handle_retry_failed_notifications(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle retry failed notifications"""
        hours_back = params.get("hours_back", 24)
        max_retries = params.get("max_retries", 3)
        
        db = next(get_db())
        
        try:
            # Find failed notifications within time window
            cutoff_time = datetime.now() - timedelta(hours=hours_back)
            
            failed_notifications = db.query(NotificationLog).filter(
                NotificationLog.status == NotificationStatus.FAILED,
                NotificationLog.created_at >= cutoff_time,
                NotificationLog.retry_count < max_retries
            ).all()
            
            retry_results = []
            
            for notification in failed_notifications:
                try:
                    # Retry sending
                    send_result = await self.email_service.send_email(
                        to_email=notification.recipient_email,
                        subject=notification.subject,
                        html_body=notification.message_body,
                        to_name=notification.recipient_name
                    )
                    
                    # Update notification log
                    notification.status = NotificationStatus.SENT
                    notification.sent_at = datetime.now()
                    notification.retry_count += 1
                    notification.provider = send_result.get("provider")
                    notification.message_id = send_result.get("message_id")
                    notification.error_message = None
                    
                    db.commit()
                    
                    retry_results.append({
                        "notification_id": notification.notification_id,
                        "success": True,
                        "retry_count": notification.retry_count
                    })
                    
                    self.notification_stats["retries"] += 1
                    
                except Exception as e:
                    # Update retry count but keep as failed
                    notification.retry_count += 1
                    notification.error_message = str(e)
                    db.commit()
                    
                    retry_results.append({
                        "notification_id": notification.notification_id,
                        "success": False,
                        "error": str(e),
                        "retry_count": notification.retry_count
                    })
            
            successful_retries = len([r for r in retry_results if r["success"]])
            
            return {
                "total_retries": len(retry_results),
                "successful": successful_retries,
                "failed": len(retry_results) - successful_retries,
                "results": retry_results
            }
            
        finally:
            db.close()
    
    # Helper Methods
    async def _create_notification_log(
        self,
        recipient_email: str,
        subject: str,
        allocation_id: Optional[str] = None,
        recipient_name: Optional[str] = None,
        template_name: Optional[str] = None,
        message_body: Optional[str] = None
    ) -> NotificationLog:
        """Create notification log entry"""
        db = next(get_db())
        
        try:
            notification = NotificationLog(
                recipient_email=recipient_email,
                recipient_name=recipient_name,
                subject=subject,
                allocation_id=allocation_id,
                template_name=template_name,
                message_body=message_body,
                status=NotificationStatus.PENDING
            )
            
            db.add(notification)
            db.commit()
            db.refresh(notification)
            
            return notification
            
        finally:
            db.close()
    
    async def _update_notification_log(
        self,
        notification_id: str,
        status: Optional[NotificationStatus] = None,
        sent_at: Optional[datetime] = None,
        delivered_at: Optional[datetime] = None,
        error_message: Optional[str] = None,
        provider: Optional[str] = None,
        message_id: Optional[str] = None
    ):
        """Update notification log entry"""
        db = next(get_db())
        
        try:
            notification = db.query(NotificationLog).filter(
                NotificationLog.notification_id == notification_id
            ).first()
            
            if notification:
                if status:
                    notification.status = status
                if sent_at:
                    notification.sent_at = sent_at
                if delivered_at:
                    notification.delivered_at = delivered_at
                if error_message:
                    notification.error_message = error_message
                if provider:
                    notification.provider = provider
                if message_id:
                    notification.message_id = message_id
                
                notification.updated_at = datetime.now()
                db.commit()
                
        finally:
            db.close()
    
    def _notification_to_dict(self, notification: NotificationLog) -> Dict[str, Any]:
        """Convert notification log to dictionary"""
        return {
            "notification_id": notification.notification_id,
            "recipient_email": notification.recipient_email,
            "recipient_name": notification.recipient_name,
            "subject": notification.subject,
            "status": notification.status,
            "sent_at": notification.sent_at.isoformat() if notification.sent_at else None,
            "delivered_at": notification.delivered_at.isoformat() if notification.delivered_at else None,
            "error_message": notification.error_message,
            "retry_count": notification.retry_count,
            "provider": notification.provider,
            "created_at": notification.created_at.isoformat(),
            "updated_at": notification.updated_at.isoformat()
        }
    
    def get_enhanced_status(self) -> Dict[str, Any]:
        """Get enhanced status with notification-specific information"""
        base_status = super().get_enhanced_status()
        base_status.update({
            "notification_stats": self.notification_stats,
            "email_service_available": True,  # Would check actual service status
            "templates_available": [
                "workload_analysis", 
                "reallocation_suggestion", 
                "urgent_reallocation", 
                "summary_report",
                "feedback_confirmation",
                "system_error",
                "welcome_setup"
            ]
        })
        return base_status


# Factory function for creating Notification Agent
async def create_notification_agent() -> NotificationAgent:
    """Create and initialize Notification Agent"""
    agent = NotificationAgent()
    
    success = await agent.initialize()
    if not success:
        raise RuntimeError("Failed to initialize Notification Agent")
    
    return agent