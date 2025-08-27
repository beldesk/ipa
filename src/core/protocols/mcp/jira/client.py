"""
JIRA MCP Client Implementation
Client for communicating with JIRA MCP Server
"""

import asyncio
import json
from typing import Dict, Any, List, Optional
from datetime import datetime
import uuid
from loguru import logger

from src.core.agents.base.mcp_protocol import MCPMessage, MCPRequest, MCPResponse, MessageType


class JIRAMCPClient:
    """
    Client for communicating with JIRA MCP Server
    
    Provides:
    - High-level interface for JIRA operations
    - Connection management and error handling
    - Request/response correlation
    - Retry logic for failed requests
    """
    
    def __init__(self, client_id: Optional[str] = None):
        self.client_id = client_id or f"jira-client-{uuid.uuid4().hex[:8]}"
        self.server_id = "jira-mcp-server"
        self.is_connected = False
        self.server_instance = None
        self.pending_requests = {}
        self.capabilities = None
    
    async def connect(self, server_instance=None) -> bool:
        """Connect to JIRA MCP Server"""
        try:
            logger.info(f"Connecting MCP client {self.client_id} to JIRA MCP Server")
            
            # For now, we'll use direct instance reference
            # In a full implementation, this would be network communication
            if server_instance:
                self.server_instance = server_instance
            else:
                from src.core.protocols.mcp.jira.server import JIRAMCPServer
                self.server_instance = JIRAMCPServer()
                await self.server_instance.start()
            
            # Initialize connection
            await self._initialize_connection()
            
            self.is_connected = True
            logger.info(f"✅ MCP client {self.client_id} connected successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to connect MCP client: {e}")
            return False
    
    async def disconnect(self) -> bool:
        """Disconnect from JIRA MCP Server"""
        try:
            logger.info(f"Disconnecting MCP client {self.client_id}")
            
            self.is_connected = False
            self.pending_requests.clear()
            
            logger.info(f"✅ MCP client {self.client_id} disconnected")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error disconnecting MCP client: {e}")
            return False
    
    async def _initialize_connection(self):
        """Initialize connection with server"""
        # Send initialize request
        response = await self._send_request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {
                "experimental": {},
                "sampling": {}
            },
            "clientInfo": {
                "name": "JIRA Resource Allocation Client",
                "version": "1.0.0"
            }
        })
        
        if response.success:
            self.capabilities = response.result.get("capabilities", {})
            logger.info(f"Initialized connection with server capabilities: {list(self.capabilities.get('tools', []))}")
        else:
            raise Exception(f"Failed to initialize connection: {response.error}")
    
    async def _send_request(self, method: str, params: Optional[Dict[str, Any]] = None) -> MCPResponse:
        """Send request to MCP server"""
        if not self.server_instance:
            raise Exception("Not connected to MCP server")
        
        # Create request
        request = MCPRequest(
            sender=self.client_id,
            recipient=self.server_id,
            method=method,
            params=params or {},
            content={"method": method, "params": params or {}}
        )
        
        # Track pending request
        self.pending_requests[request.id] = request
        
        try:
            # Send to server (direct call for now)
            response = await self.server_instance.handle_message(request)
            
            if response:
                return response
            else:
                raise Exception("No response received")
                
        except Exception as e:
            logger.error(f"Request failed: {e}")
            raise
        finally:
            # Clean up pending request
            self.pending_requests.pop(request.id, None)
    
    async def ping(self) -> bool:
        """Ping server to check health"""
        try:
            response = await self._send_request("ping")
            return response.success
        except Exception as e:
            logger.error(f"Ping failed: {e}")
            return False
    
    async def list_tools(self) -> List[Dict[str, Any]]:
        """List available tools"""
        response = await self._send_request("tools/list")
        if response.success:
            return response.result.get("tools", []) if response.result else []
        else:
            raise Exception(f"Failed to list tools: {response.error}")
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Call a tool on the server"""
        response = await self._send_request("tools/call", {
            "name": tool_name,
            "arguments": arguments
        })
        
        if response.success:
            # Extract result from content
            content = response.result.get("content", []) if response.result else []
            if content and content[0].get("type") == "text":
                return json.loads(content[0]["text"])
            else:
                return response.result or {}
        else:
            raise Exception(f"Tool call failed: {response.error}")
    
    async def list_resources(self) -> List[Dict[str, Any]]:
        """List available resources"""
        response = await self._send_request("resources/list")
        if response.success:
            return response.result.get("resources", []) if response.result else []
        else:
            raise Exception(f"Failed to list resources: {response.error}")
    
    async def read_resource(self, uri: str) -> Dict[str, Any]:
        """Read a resource"""
        response = await self._send_request("resources/read", {"uri": uri})
        if response.success:
            contents = response.result.get("contents", []) if response.result else []
            if contents:
                return json.loads(contents[0]["text"])
            else:
                return {}
        else:
            raise Exception(f"Failed to read resource: {response.error}")
    
    # High-level JIRA operations
    async def fetch_issues(self, 
                          jql: Optional[str] = None,
                          project_keys: Optional[List[str]] = None,
                          assignee: Optional[str] = None,
                          status: Optional[List[str]] = None,
                          max_results: int = 100) -> Dict[str, Any]:
        """Fetch JIRA issues with filtering"""
        return await self.call_tool("fetch_issues", {
            "jql": jql,
            "project_keys": project_keys,
            "assignee": assignee,
            "status": status,
            "max_results": max_results
        })
    
    async def fetch_project(self, project_key: str) -> Dict[str, Any]:
        """Fetch JIRA project information"""
        return await self.call_tool("fetch_project", {
            "project_key": project_key
        })
    
    async def update_issue(self, 
                          issue_key: str,
                          fields: Dict[str, Any],
                          notify_users: bool = True) -> Dict[str, Any]:
        """Update JIRA issue"""
        return await self.call_tool("update_issue", {
            "issue_key": issue_key,
            "fields": fields,
            "notify_users": notify_users
        })
    
    async def assign_issue(self, 
                          issue_key: str,
                          assignee: str,
                          comment: Optional[str] = None) -> Dict[str, Any]:
        """Assign JIRA issue to user"""
        return await self.call_tool("assign_issue", {
            "issue_key": issue_key,
            "assignee": assignee,
            "comment": comment
        })
    
    async def analyze_workload(self, 
                              project_key: str,
                              include_completed: bool = False) -> Dict[str, Any]:
        """Analyze team workload for project"""
        return await self.call_tool("analyze_workload", {
            "project_key": project_key,
            "include_completed": include_completed
        })
    
    # Resource access methods
    async def get_issues_stream(self) -> Dict[str, Any]:
        """Get issues resource stream"""
        return await self.read_resource("jira://issues")
    
    async def get_projects_info(self) -> Dict[str, Any]:
        """Get projects resource"""
        return await self.read_resource("jira://projects")
    
    async def get_workload_data(self, project_key: Optional[str] = None) -> Dict[str, Any]:
        """Get workload resource"""
        uri = f"jira://workload/{project_key}" if project_key else "jira://workload"
        return await self.read_resource(uri)


class JIRAMCPClientPool:
    """
    Pool of JIRA MCP clients for high-throughput scenarios
    """
    
    def __init__(self, pool_size: int = 5):
        self.pool_size = pool_size
        self.clients: List[JIRAMCPClient] = []
        self.available_clients = asyncio.Queue()
        self.server_instance = None
    
    async def initialize(self, server_instance=None):
        """Initialize client pool"""
        logger.info(f"Initializing MCP client pool with {self.pool_size} clients")
        
        # Store server instance reference
        self.server_instance = server_instance
        
        # Create and connect clients
        for i in range(self.pool_size):
            client = JIRAMCPClient(f"pooled-client-{i}")
            await client.connect(server_instance)
            self.clients.append(client)
            await self.available_clients.put(client)
        
        logger.info(f"✅ MCP client pool initialized with {len(self.clients)} clients")
    
    async def get_client(self) -> JIRAMCPClient:
        """Get available client from pool"""
        return await self.available_clients.get()
    
    async def return_client(self, client: JIRAMCPClient):
        """Return client to pool"""
        await self.available_clients.put(client)
    
    async def shutdown(self):
        """Shutdown all clients in pool"""
        logger.info("Shutting down MCP client pool")
        
        for client in self.clients:
            await client.disconnect()
        
        self.clients.clear()
        
        # Clear queue
        while not self.available_clients.empty():
            await self.available_clients.get()
        
        logger.info("✅ MCP client pool shutdown complete")
    
    async def execute_with_client(self, operation):
        """Execute operation with pooled client"""
        client = await self.get_client()
        try:
            return await operation(client)
        finally:
            await self.return_client(client)


# Context manager for single client usage
class JIRAMCPClientContext:
    """Context manager for JIRA MCP Client"""
    
    def __init__(self, client_id: Optional[str] = None, server_instance=None):
        self.client_id = client_id
        self.server_instance = server_instance
        self.client = None
    
    async def __aenter__(self) -> JIRAMCPClient:
        self.client = JIRAMCPClient(self.client_id)
        await self.client.connect(self.server_instance)
        return self.client
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.client:
            await self.client.disconnect()