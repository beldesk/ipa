"""
Model Context Protocol (MCP) implementation for agent communication
Base classes and interfaces for the agentic AI system
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Union, Callable
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum
import asyncio
import uuid
import json
from loguru import logger


class MessageType(str, Enum):
    """MCP message types"""
    REQUEST = "request"
    RESPONSE = "response"
    NOTIFICATION = "notification"
    ERROR = "error"


class ToolType(str, Enum):
    """Types of tools available to agents"""
    JIRA_API = "jira_api"
    JIRA_MCP = "jira_mcp"
    EMAIL_SENDER = "email_sender"
    DATABASE_QUERY = "database_query"
    AI_INFERENCE = "ai_inference"
    WEBHOOK = "webhook"


class AgentStatus(str, Enum):
    """Agent execution status"""
    IDLE = "idle"
    BUSY = "busy"
    ERROR = "error"
    OFFLINE = "offline"


class MCPMessage(BaseModel):
    """Base MCP message structure"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    type: MessageType
    timestamp: datetime = Field(default_factory=datetime.now)
    sender: str
    recipient: Optional[str] = None
    content: Dict[str, Any]
    metadata: Optional[Dict[str, Any]] = {}


class MCPRequest(MCPMessage):
    """MCP request message"""
    type: MessageType = MessageType.REQUEST
    method: str
    params: Dict[str, Any] = {}
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.type = MessageType.REQUEST


class MCPResponse(MCPMessage):
    """MCP response message"""
    type: MessageType = MessageType.RESPONSE
    request_id: str
    success: bool
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.type = MessageType.RESPONSE


class MCPTool(BaseModel):
    """Base tool definition for MCP"""
    name: str
    tool_type: ToolType
    description: str
    parameters: Dict[str, Any]
    required_permissions: List[str] = []
    timeout_seconds: int = 30


class MCPToolResult(BaseModel):
    """Result from tool execution"""
    tool_name: str
    success: bool
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    execution_time_ms: int
    metadata: Optional[Dict[str, Any]] = {}


class MCPAgent(ABC):
    """Base class for all MCP agents"""
    
    def __init__(self, agent_id: str, agent_name: str, description: str):
        self.agent_id = agent_id
        self.agent_name = agent_name
        self.description = description
        self.status = AgentStatus.IDLE
        self.tools: Dict[str, MCPTool] = {}
        self.message_handlers: Dict[str, Callable] = {}
        self.created_at = datetime.now()
        self.last_activity = datetime.now()
        self.metrics = {
            "messages_processed": 0,
            "tools_executed": 0,
            "errors": 0,
            "avg_response_time_ms": 0.0
        }
    
    @abstractmethod
    async def initialize(self) -> bool:
        """Initialize the agent and its resources"""
        pass
    
    @abstractmethod
    async def shutdown(self) -> bool:
        """Shutdown the agent and cleanup resources"""
        pass
    
    async def process_message(self, message: MCPMessage) -> Optional[MCPResponse]:
        """Process incoming MCP message"""
        try:
            self.last_activity = datetime.now()
            self.metrics["messages_processed"] += 1
            
            logger.debug(f"Agent {self.agent_name} processing message: {message.id}")
            
            if message.type == MessageType.REQUEST:
                return await self.handle_request(message)
            elif message.type == MessageType.NOTIFICATION:
                await self.handle_notification(message)
                return None
            else:
                logger.warning(f"Unsupported message type: {message.type}")
                return None
                
        except Exception as e:
            self.metrics["errors"] += 1
            logger.error(f"Error processing message in {self.agent_name}: {e}")
            
            if message.type == MessageType.REQUEST:
                return MCPResponse(
                    sender=self.agent_id,
                    recipient=message.sender,
                    request_id=message.id,
                    success=False,
                    error=str(e),
                    content={}
                )
            return None
    
    async def handle_request(self, request: MCPMessage) -> MCPResponse:
        """Handle incoming request message"""
        method = request.content.get("method")
        
        if method in self.message_handlers:
            try:
                result = await self.message_handlers[method](request.content.get("params", {}))
                return MCPResponse(
                    sender=self.agent_id,
                    recipient=request.sender,
                    request_id=request.id,
                    success=True,
                    result=result,
                    content={}
                )
            except Exception as e:
                return MCPResponse(
                    sender=self.agent_id,
                    recipient=request.sender,
                    request_id=request.id,
                    success=False,
                    error=str(e),
                    content={}
                )
        else:
            return MCPResponse(
                sender=self.agent_id,
                recipient=request.sender,
                request_id=request.id,
                success=False,
                error=f"Unknown method: {method}",
                content={}
            )
    
    async def handle_notification(self, notification: MCPMessage):
        """Handle incoming notification message"""
        logger.info(f"Agent {self.agent_name} received notification: {notification.content}")
    
    def register_tool(self, tool: MCPTool):
        """Register a new tool with the agent"""
        self.tools[tool.name] = tool
        logger.info(f"Registered tool '{tool.name}' with agent {self.agent_name}")
    
    def register_message_handler(self, method: str, handler: Callable):
        """Register a message handler for a specific method"""
        self.message_handlers[method] = handler
        logger.debug(f"Registered handler for method '{method}' in agent {self.agent_name}")
    
    async def execute_tool(self, tool_name: str, params: Dict[str, Any]) -> MCPToolResult:
        """Execute a registered tool"""
        if tool_name not in self.tools:
            return MCPToolResult(
                tool_name=tool_name,
                success=False,
                error=f"Tool '{tool_name}' not found",
                execution_time_ms=0
            )
        
        tool = self.tools[tool_name]
        start_time = datetime.now()
        
        try:
            self.metrics["tools_executed"] += 1
            result = await self._execute_tool_implementation(tool, params)
            execution_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            return MCPToolResult(
                tool_name=tool_name,
                success=True,
                result=result,
                execution_time_ms=execution_time
            )
            
        except Exception as e:
            execution_time = int((datetime.now() - start_time).total_seconds() * 1000)
            logger.error(f"Tool execution failed for {tool_name}: {e}")
            
            return MCPToolResult(
                tool_name=tool_name,
                success=False,
                error=str(e),
                execution_time_ms=execution_time
            )
    
    @abstractmethod
    async def _execute_tool_implementation(self, tool: MCPTool, params: Dict[str, Any]) -> Dict[str, Any]:
        """Implement tool execution logic in subclasses"""
        pass
    
    def get_status(self) -> Dict[str, Any]:
        """Get agent status and metrics"""
        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "last_activity": self.last_activity.isoformat(),
            "tools_count": len(self.tools),
            "metrics": self.metrics
        }


class MCPToolExecutor:
    """Utility class for executing tools across agents"""
    
    def __init__(self):
        self.agents: Dict[str, MCPAgent] = {}
    
    def register_agent(self, agent: MCPAgent):
        """Register an agent with the executor"""
        self.agents[agent.agent_id] = agent
        logger.info(f"Registered agent: {agent.agent_name}")
    
    async def execute_tool_on_agent(self, agent_id: str, tool_name: str, params: Dict[str, Any]) -> MCPToolResult:
        """Execute a tool on a specific agent"""
        if agent_id not in self.agents:
            return MCPToolResult(
                tool_name=tool_name,
                success=False,
                error=f"Agent '{agent_id}' not found",
                execution_time_ms=0
            )
        
        agent = self.agents[agent_id]
        return await agent.execute_tool(tool_name, params)
    
    async def send_message(self, sender_id: str, recipient_id: str, message: MCPMessage) -> Optional[MCPResponse]:
        """Send a message between agents"""
        if recipient_id not in self.agents:
            logger.error(f"Recipient agent '{recipient_id}' not found")
            return None
        
        recipient_agent = self.agents[recipient_id]
        return await recipient_agent.process_message(message)
    
    def get_all_agents_status(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all registered agents"""
        return {agent_id: agent.get_status() for agent_id, agent in self.agents.items()}