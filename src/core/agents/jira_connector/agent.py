"""
JIRA Connector Agent - Main agent implementation
Provides JIRA integration using MCP Server and protocols
"""

from typing import Dict, Any
from datetime import datetime
import asyncio
from loguru import logger

from src.core.agents.base.agent_base import BaseJIRAAgent
from src.core.agents.base.mcp_protocol import MCPTool, AgentStatus, ToolType
from src.core.agents.jira_connector.models import JIRAQueryParams, TeamWorkloadAnalysis
from src.core.protocols.mcp.jira.client import JIRAMCPClient, JIRAMCPClientContext
from src.core.protocols.mcp.jira.server import JIRAMCPServer
from src.infrastructure.config.settings import settings


class JIRAConnectorAgent(BaseJIRAAgent):
    """
    JIRA Connector Agent
    
    Responsibilities:
    - Fetch JIRA tasks, issues, and project data
    - Normalize data into structured format
    - Provide workload analysis capabilities
    - Update JIRA issues when needed
    """
    
    def __init__(self):
        super().__init__(
            agent_id="jira_connector",
            agent_name="JIRA Connector Agent",
            description="Provides JIRA integration and data fetching capabilities via MCP Server"
        )
        self.mcp_client = None
        self.mcp_server = None
        self.last_sync_time = None
        self.connection_verified = False
    
    async def _initialize_agent_specific(self):
        """Initialize JIRA-specific components"""
        try:
            logger.info("Initializing JIRA Connector Agent with MCP Server...")
            
            # Initialize MCP Server
            self.mcp_server = JIRAMCPServer()
            await self.mcp_server.start()
            
            # Initialize MCP Client
            self.mcp_client = JIRAMCPClient(f"{self.agent_id}-client")
            await self.mcp_client.connect(self.mcp_server)
            
            # Register JIRA tools (now using MCP tools)
            self._register_jira_mcp_tools()
            
            # Register message handlers
            self._register_message_handlers()
            
            # Verify JIRA connection via MCP
            await self._verify_mcp_connection()
            
            logger.info("✅ JIRA Connector Agent initialized successfully with MCP Server")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize JIRA Connector Agent: {e}")
            raise
    
    async def _shutdown_agent_specific(self):
        """Shutdown JIRA-specific components"""
        logger.info("Shutting down JIRA Connector Agent...")
        
        if self.mcp_client:
            await self.mcp_client.disconnect()
        
        if self.mcp_server:
            await self.mcp_server.stop()
        
        self.connection_verified = False
    
    def _register_jira_mcp_tools(self):
        """Register all JIRA MCP tools"""
        # Get tools from MCP server capabilities
        try:
            tools_list = asyncio.create_task(self.mcp_client.list_tools())
            # Convert MCP tools to internal tool format for compatibility
            tool_count = 0
            
            # We'll register the MCP tools as internal tools for the agent
            mcp_tools = [
                MCPTool(
                    name="fetch_jira_issues",
                    tool_type=ToolType.JIRA_MCP,
                    description="Fetch JIRA issues via MCP Server",
                    parameters={}
                ),
                MCPTool(
                    name="fetch_jira_project", 
                    tool_type=ToolType.JIRA_MCP,
                    description="Fetch JIRA project via MCP Server",
                    parameters={}
                ),
                MCPTool(
                    name="analyze_team_workload",
                    tool_type=ToolType.JIRA_MCP, 
                    description="Analyze team workload via MCP Server",
                    parameters={}
                ),
                MCPTool(
                    name="update_jira_issue",
                    tool_type=ToolType.JIRA_MCP,
                    description="Update JIRA issue via MCP Server", 
                    parameters={}
                ),
                MCPTool(
                    name="assign_jira_issue",
                    tool_type=ToolType.JIRA_MCP,
                    description="Assign JIRA issue via MCP Server",
                    parameters={}
                )
            ]
            
            for tool in mcp_tools:
                self.register_tool(tool)
                tool_count += 1
            
            logger.info(f"Registered {tool_count} JIRA MCP tools")
            
        except Exception as e:
            logger.error(f"Failed to register MCP tools: {e}")
    
    def _register_message_handlers(self):
        """Register message handlers for JIRA operations"""
        handlers = {
            "fetch_issues": self._handle_fetch_issues,
            "fetch_project": self._handle_fetch_project,
            "analyze_workload": self._handle_analyze_workload,
            "update_issue": self._handle_update_issue,
            "assign_issue": self._handle_assign_issue,
            "sync_project_data": self._handle_sync_project_data,
            "get_connection_status": self._handle_get_connection_status
        }
        
        for method, handler in handlers.items():
            self.register_message_handler(method, handler)
        
        logger.info(f"Registered {len(handlers)} message handlers")
    
    async def _execute_agent_tool(self, tool: MCPTool, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute JIRA-specific tools via MCP Server"""
        tool_name = tool.name
        
        try:
            # Map internal tool names to MCP tool names
            mcp_tool_map = {
                "fetch_jira_issues": "fetch_issues",
                "fetch_jira_project": "fetch_project",
                "analyze_team_workload": "analyze_workload",
                "update_jira_issue": "update_issue",
                "assign_jira_issue": "assign_issue"
            }
            
            mcp_tool_name = mcp_tool_map.get(tool_name)
            if not mcp_tool_name:
                raise ValueError(f"Unknown tool: {tool_name}")
            
            # Execute via MCP client
            return await self.mcp_client.call_tool(mcp_tool_name, params)
                
        except Exception as e:
            logger.error(f"MCP tool execution failed for {tool_name}: {e}")
            raise
    
    async def _verify_mcp_connection(self):
        """Verify connection to JIRA via MCP Server"""
        try:
            logger.info("Verifying JIRA connection via MCP Server...")
            
            # Test connection via MCP ping
            is_healthy = await self.mcp_client.ping()
            
            if is_healthy:
                logger.info("✅ Connected to JIRA via MCP Server successfully")
                self.connection_verified = True
            else:
                raise Exception("MCP Server health check failed")
                
        except Exception as e:
            logger.error(f"❌ JIRA MCP connection failed: {e}")
            self.connection_verified = False
            raise
    
    # Message Handlers
    async def _handle_fetch_issues(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle fetch issues request"""
        logger.info(f"Fetching JIRA issues with params: {params}")
        
        # Validate parameters
        query_params = JIRAQueryParams(**params)
        
        # Execute fetch via MCP client
        result = await self.mcp_client.fetch_issues(**query_params.dict())
        
        # Update sync time
        self.last_sync_time = datetime.now()
        
        logger.info(f"Fetched {len(result['issues'])} issues from JIRA via MCP")
        return result
    
    async def _handle_fetch_project(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle fetch project request"""
        project_key = params.get("project_key")
        if not project_key:
            raise ValueError("project_key is required")
        
        logger.info(f"Fetching JIRA project: {project_key}")
        
        result = await self.mcp_client.fetch_project(project_key)
        
        logger.info(f"Fetched project: {result['name']}")
        return result
    
    async def _handle_analyze_workload(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle workload analysis request"""
        project_key = params.get("project_key")
        if not project_key:
            raise ValueError("project_key is required")
        
        include_completed = params.get("include_completed", False)
        
        logger.info(f"Analyzing workload for project: {project_key}")
        
        result = await self.mcp_client.analyze_workload(project_key, include_completed)
        
        logger.info(f"Workload analysis complete: {result['total_issues']} issues, {len(result['individual_workloads'])} team members")
        return result
    
    async def _handle_update_issue(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle update issue request"""
        issue_key = params.get("issue_key")
        fields = params.get("fields")
        notify_users = params.get("notify_users", True)
        
        if not issue_key or not fields:
            raise ValueError("issue_key and fields are required")
        
        logger.info(f"Updating JIRA issue: {issue_key}")
        
        result = await self.mcp_client.update_issue(issue_key, fields, notify_users)
        
        logger.info(f"Updated issue {issue_key}")
        return result
    
    async def _handle_assign_issue(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle assign issue request"""
        issue_key = params.get("issue_key")
        assignee = params.get("assignee")
        comment = params.get("comment")
        
        if not issue_key or not assignee:
            raise ValueError("issue_key and assignee are required")
        
        logger.info(f"Assigning JIRA issue {issue_key} to {assignee}")
        
        result = await self.mcp_client.assign_issue(issue_key, assignee, comment)
        
        logger.info(f"Assigned issue {issue_key} to {assignee}")
        return result
    
    async def _handle_sync_project_data(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle sync project data request"""
        project_key = params.get("project_key", settings.jira.project_key)
        if not project_key:
            raise ValueError("project_key is required")
        
        logger.info(f"Syncing project data for: {project_key}")
        
        # Fetch project info
        project_result = await self._handle_fetch_project({"project_key": project_key})
        
        # Fetch all active issues
        issues_result = await self._handle_fetch_issues({
            "project_keys": [project_key],
            "status": ["Open", "In Progress", "In Review", "Testing"],
            "max_results": 500
        })
        
        # Perform workload analysis
        workload_result = await self._handle_analyze_workload({
            "project_key": project_key,
            "include_completed": False
        })
        
        self.last_sync_time = datetime.now()
        
        sync_result = {
            "project": project_result,
            "issues": issues_result,
            "workload_analysis": workload_result,
            "sync_timestamp": self.last_sync_time.isoformat(),
            "total_issues": issues_result["total"]
        }
        
        logger.info(f"Project sync complete: {sync_result['total_issues']} issues")
        return sync_result
    
    async def _handle_get_connection_status(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle connection status request"""
        return {
            "connected": self.connection_verified,
            "jira_url": settings.jira.base_url,
            "last_sync": self.last_sync_time.isoformat() if self.last_sync_time else None,
            "agent_status": self.status.value
        }
    
    def get_enhanced_status(self) -> Dict[str, Any]:
        """Get enhanced status with JIRA-specific information"""
        base_status = super().get_enhanced_status()
        base_status.update({
            "jira_connected": self.connection_verified,
            "jira_url": settings.jira.base_url,
            "last_sync_time": self.last_sync_time.isoformat() if self.last_sync_time else None,
            "tools_count": len(self.tools)
        })
        return base_status


# Factory function for creating JIRA Connector Agent
async def create_jira_connector_agent() -> JIRAConnectorAgent:
    """Create and initialize JIRA Connector Agent"""
    agent = JIRAConnectorAgent()
    
    success = await agent.initialize()
    if not success:
        raise RuntimeError("Failed to initialize JIRA Connector Agent")
    
    return agent