"""
Base agent class extending MCP protocol for JIRA Resource Allocation System
"""

from abc import abstractmethod
from typing import Dict, Any, List, Optional
from datetime import datetime
import asyncio
from loguru import logger

from src.core.agents.base.mcp_protocol import MCPAgent, MCPTool, MCPToolResult, AgentStatus
from src.infrastructure.config.database import get_db
from src.infrastructure.database.models.database import AuditLog


class BaseJIRAAgent(MCPAgent):
    """Base class for JIRA-specific agents with common functionality"""
    
    def __init__(self, agent_id: str, agent_name: str, description: str):
        super().__init__(agent_id, agent_name, description)
        self.audit_enabled = True
        self.performance_tracking = True
        
    async def initialize(self) -> bool:
        """Initialize the agent"""
        try:
            logger.info(f"Initializing agent: {self.agent_name}")
            
            # Register common message handlers
            self.register_message_handler("get_status", self._handle_get_status)
            self.register_message_handler("health_check", self._handle_health_check)
            self.register_message_handler("get_metrics", self._handle_get_metrics)
            
            # Call subclass initialization
            await self._initialize_agent_specific()
            
            self.status = AgentStatus.IDLE
            await self._audit_log("agent_initialized", {"agent_name": self.agent_name})
            
            logger.info(f"✅ Agent {self.agent_name} initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize agent {self.agent_name}: {e}")
            self.status = AgentStatus.ERROR
            return False
    
    async def shutdown(self) -> bool:
        """Shutdown the agent"""
        try:
            logger.info(f"Shutting down agent: {self.agent_name}")
            
            # Call subclass shutdown
            await self._shutdown_agent_specific()
            
            self.status = AgentStatus.OFFLINE
            await self._audit_log("agent_shutdown", {"agent_name": self.agent_name})
            
            logger.info(f"✅ Agent {self.agent_name} shutdown successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to shutdown agent {self.agent_name}: {e}")
            return False
    
    @abstractmethod
    async def _initialize_agent_specific(self):
        """Implement agent-specific initialization"""
        pass
    
    @abstractmethod
    async def _shutdown_agent_specific(self):
        """Implement agent-specific shutdown"""
        pass
    
    async def _execute_tool_implementation(self, tool: MCPTool, params: Dict[str, Any]) -> Dict[str, Any]:
        """Base tool execution with common functionality"""
        start_time = datetime.now()
        
        try:
            # Log tool execution start
            await self._audit_log("tool_execution_started", {
                "tool_name": tool.name,
                "tool_type": tool.tool_type.value,
                "params": params
            })
            
            # Execute agent-specific tool logic
            result = await self._execute_agent_tool(tool, params)
            
            # Log successful execution
            execution_time = int((datetime.now() - start_time).total_seconds() * 1000)
            await self._audit_log("tool_execution_completed", {
                "tool_name": tool.name,
                "execution_time_ms": execution_time,
                "success": True
            })
            
            return result
            
        except Exception as e:
            # Log failed execution
            execution_time = int((datetime.now() - start_time).total_seconds() * 1000)
            await self._audit_log("tool_execution_failed", {
                "tool_name": tool.name,
                "execution_time_ms": execution_time,
                "error": str(e)
            })
            raise
    
    @abstractmethod
    async def _execute_agent_tool(self, tool: MCPTool, params: Dict[str, Any]) -> Dict[str, Any]:
        """Implement agent-specific tool execution"""
        pass
    
    async def _audit_log(self, event_type: str, event_data: Dict[str, Any]):
        """Create audit log entry"""
        if not self.audit_enabled:
            return
        
        try:
            # Get database session
            db = next(get_db())
            
            # Create audit log entry
            audit_entry = AuditLog(
                event_type=event_type,
                component=self.agent_name,
                event_data=event_data,
                metadata={
                    "agent_id": self.agent_id,
                    "agent_status": self.status.value
                }
            )
            
            db.add(audit_entry)
            db.commit()
            
        except Exception as e:
            logger.error(f"Failed to create audit log: {e}")
    
    async def _handle_get_status(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle get status request"""
        return self.get_status()
    
    async def _handle_health_check(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle health check request"""
        return {
            "healthy": self.status != AgentStatus.ERROR,
            "status": self.status.value,
            "uptime_seconds": (datetime.now() - self.created_at).total_seconds(),
            "last_activity": self.last_activity.isoformat()
        }
    
    async def _handle_get_metrics(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle get metrics request"""
        return {
            "agent_metrics": self.metrics,
            "tools_available": list(self.tools.keys()),
            "handlers_registered": list(self.message_handlers.keys())
        }
    
    def get_enhanced_status(self) -> Dict[str, Any]:
        """Get enhanced status with JIRA-specific information"""
        base_status = self.get_status()
        base_status.update({
            "audit_enabled": self.audit_enabled,
            "performance_tracking": self.performance_tracking,
            "uptime_seconds": (datetime.now() - self.created_at).total_seconds()
        })
        return base_status


class AgentCoordinator:
    """Coordinates communication and task delegation between agents"""
    
    def __init__(self):
        self.agents: Dict[str, BaseJIRAAgent] = {}
        self.task_queue = asyncio.Queue()
        self.running = False
        
    def register_agent(self, agent: BaseJIRAAgent):
        """Register an agent with the coordinator"""
        self.agents[agent.agent_id] = agent
        logger.info(f"Registered agent {agent.agent_name} with coordinator")
    
    async def start(self):
        """Start the coordinator"""
        self.running = True
        logger.info("Agent coordinator started")
        
        # Start task processing loop
        asyncio.create_task(self._process_tasks())
    
    async def stop(self):
        """Stop the coordinator"""
        self.running = False
        logger.info("Agent coordinator stopped")
    
    async def _process_tasks(self):
        """Process tasks from the queue"""
        while self.running:
            try:
                # Wait for tasks with timeout
                task = await asyncio.wait_for(self.task_queue.get(), timeout=1.0)
                await self._execute_task(task)
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Error processing task: {e}")
    
    async def _execute_task(self, task: Dict[str, Any]):
        """Execute a coordination task"""
        task_type = task.get("type")
        
        if task_type == "workflow":
            await self._execute_workflow(task)
        elif task_type == "broadcast":
            await self._broadcast_message(task)
        else:
            logger.warning(f"Unknown task type: {task_type}")
    
    async def _execute_workflow(self, workflow_task: Dict[str, Any]):
        """Execute a workflow across multiple agents"""
        workflow_id = workflow_task.get("workflow_id")
        steps = workflow_task.get("steps", [])
        
        logger.info(f"Executing workflow {workflow_id} with {len(steps)} steps")
        
        for step in steps:
            agent_id = step.get("agent_id")
            method = step.get("method")
            params = step.get("params", {})
            
            if agent_id in self.agents:
                agent = self.agents[agent_id]
                
                # Create request message
                from src.core.agents.base.mcp_protocol import MCPRequest
                request = MCPRequest(
                    sender="coordinator",
                    recipient=agent_id,
                    method=method,
                    params=params,
                    content={"method": method, "params": params}
                )
                
                # Process request
                response = await agent.process_message(request)
                
                if response and not response.success:
                    logger.error(f"Workflow step failed: {response.error}")
                    break
            else:
                logger.error(f"Agent {agent_id} not found for workflow step")
                break
    
    async def _broadcast_message(self, broadcast_task: Dict[str, Any]):
        """Broadcast a message to all or selected agents"""
        message = broadcast_task.get("message")
        target_agents = broadcast_task.get("target_agents", list(self.agents.keys()))
        
        for agent_id in target_agents:
            if agent_id in self.agents:
                agent = self.agents[agent_id]
                await agent.process_message(message)
    
    async def submit_workflow(self, workflow_task: Dict[str, Any]):
        """Submit a workflow task for execution"""
        await self.task_queue.put(workflow_task)
    
    def get_coordinator_status(self) -> Dict[str, Any]:
        """Get coordinator status"""
        return {
            "running": self.running,
            "registered_agents": len(self.agents),
            "agents": {agent_id: agent.get_enhanced_status() for agent_id, agent in self.agents.items()},
            "queue_size": self.task_queue.qsize()
        }