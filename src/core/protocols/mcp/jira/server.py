"""
JIRA MCP Server Implementation
Provides standardized MCP interface for JIRA data access
"""

import asyncio
import json
from typing import Dict, Any, List, Optional, AsyncGenerator
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
import httpx
from loguru import logger

from src.core.agents.base.mcp_protocol import MCPMessage, MCPRequest, MCPResponse, MessageType
from src.infrastructure.config.settings import settings


@dataclass
class MCPServerCapability:
    """Defines server capabilities"""
    name: str
    version: str
    description: str
    tools: List[str]
    resources: List[str]


@dataclass
class MCPTool:
    """MCP Tool definition"""
    name: str
    description: str
    input_schema: Dict[str, Any]


@dataclass
class MCPResource:
    """MCP Resource definition"""
    uri: str
    name: str
    description: str
    mime_type: str


class JIRAMCPServer:
    """
    JIRA MCP Server implementing standardized protocol for JIRA data access
    
    Provides:
    - Tools for JIRA operations (fetch, update, analyze)
    - Resources for JIRA data streams
    - Standardized error handling and logging
    - Connection management and health checks
    """
    
    def __init__(self):
        self.server_id = "jira-mcp-server"
        self.version = "1.0.0"
        self.is_running = False
        self.jira_client = None
        self.capabilities = None
        self._setup_capabilities()
    
    def _setup_capabilities(self):
        """Setup server capabilities"""
        self.capabilities = MCPServerCapability(
            name="JIRA MCP Server",
            version=self.version,
            description="Provides MCP interface for JIRA operations",
            tools=[
                "fetch_issues",
                "fetch_project",
                "fetch_user",
                "update_issue", 
                "assign_issue",
                "create_issue",
                "get_issue_transitions",
                "transition_issue",
                "add_comment",
                "search_users",
                "get_project_versions",
                "analyze_workload",
                "get_issue_history"
            ],
            resources=[
                "jira://issues",
                "jira://projects", 
                "jira://users",
                "jira://workload",
                "jira://history"
            ]
        )
    
    async def start(self) -> bool:
        """Start the MCP server"""
        try:
            logger.info(f"Starting {self.capabilities.name} v{self.version}")
            
            # Initialize JIRA client
            self.jira_client = JIRAAPIClient()
            
            # Test connection
            await self._health_check()
            
            self.is_running = True
            logger.info(f"✅ {self.capabilities.name} started successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to start JIRA MCP Server: {e}")
            return False
    
    async def stop(self) -> bool:
        """Stop the MCP server"""
        try:
            logger.info("Stopping JIRA MCP Server...")
            
            if self.jira_client:
                await self.jira_client.close()
            
            self.is_running = False
            logger.info("✅ JIRA MCP Server stopped successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error stopping JIRA MCP Server: {e}")
            return False
    
    async def _health_check(self) -> bool:
        """Perform health check"""
        try:
            response = await self.jira_client.get("serverInfo")
            logger.info(f"✅ Connected to JIRA: {response.get('serverTitle', 'Unknown')} v{response.get('version', 'Unknown')}")
            return True
        except Exception as e:
            logger.error(f"❌ JIRA health check failed: {e}")
            raise
    
    async def handle_message(self, message: MCPMessage) -> Optional[MCPResponse]:
        """Handle incoming MCP message"""
        if not self.is_running:
            return MCPResponse(
                sender=self.server_id,
                recipient=message.sender,
                request_id=message.id,
                success=False,
                error="Server not running",
                content={}
            )
        
        try:
            if message.type == MessageType.REQUEST:
                return await self._handle_request(message)
            else:
                logger.warning(f"Unsupported message type: {message.type}")
                return None
                
        except Exception as e:
            logger.error(f"Error handling message: {e}")
            return MCPResponse(
                sender=self.server_id,
                recipient=message.sender,
                request_id=message.id,
                success=False,
                error=str(e),
                content={}
            )
    
    async def _handle_request(self, request: MCPMessage) -> MCPResponse:
        """Handle MCP request"""
        method = request.content.get("method")
        params = request.content.get("params", {})
        
        # Route to appropriate handler
        handler_map = {
            "initialize": self._handle_initialize,
            "tools/list": self._handle_list_tools,
            "tools/call": self._handle_call_tool,
            "resources/list": self._handle_list_resources,
            "resources/read": self._handle_read_resource,
            "ping": self._handle_ping
        }
        
        if method in handler_map:
            try:
                result = await handler_map[method](params)
                return MCPResponse(
                    sender=self.server_id,
                    recipient=request.sender,
                    request_id=request.id,
                    success=True,
                    result=result,
                    content={}
                )
            except Exception as e:
                return MCPResponse(
                    sender=self.server_id,
                    recipient=request.sender,
                    request_id=request.id,
                    success=False,
                    error=str(e),
                    content={}
                )
        else:
            return MCPResponse(
                sender=self.server_id,
                recipient=request.sender,
                request_id=request.id,
                success=False,
                error=f"Unknown method: {method}",
                content={}
            )
    
    async def _handle_initialize(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle initialization request"""
        return {
            "protocolVersion": "2024-11-05",
            "capabilities": asdict(self.capabilities),
            "serverInfo": {
                "name": self.capabilities.name,
                "version": self.version
            }
        }
    
    async def _handle_ping(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle ping request"""
        await self._health_check()
        return {"status": "healthy", "timestamp": datetime.now().isoformat()}
    
    async def _handle_list_tools(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle list tools request"""
        tools = [
            MCPTool(
                name="fetch_issues",
                description="Fetch JIRA issues with optional filtering",
                input_schema={
                    "type": "object",
                    "properties": {
                        "jql": {"type": "string", "description": "JQL query string"},
                        "project_keys": {"type": "array", "items": {"type": "string"}},
                        "assignee": {"type": "string"},
                        "status": {"type": "array", "items": {"type": "string"}},
                        "max_results": {"type": "integer", "maximum": 500}
                    }
                }
            ),
            MCPTool(
                name="fetch_project",
                description="Fetch JIRA project information",
                input_schema={
                    "type": "object",
                    "properties": {
                        "project_key": {"type": "string", "description": "Project key"}
                    },
                    "required": ["project_key"]
                }
            ),
            MCPTool(
                name="update_issue",
                description="Update JIRA issue fields",
                input_schema={
                    "type": "object",
                    "properties": {
                        "issue_key": {"type": "string", "description": "Issue key"},
                        "fields": {"type": "object", "description": "Fields to update"},
                        "notify_users": {"type": "boolean", "default": True}
                    },
                    "required": ["issue_key", "fields"]
                }
            ),
            MCPTool(
                name="assign_issue",
                description="Assign issue to user",
                input_schema={
                    "type": "object",
                    "properties": {
                        "issue_key": {"type": "string", "description": "Issue key"},
                        "assignee": {"type": "string", "description": "User account ID"},
                        "comment": {"type": "string", "description": "Optional comment"}
                    },
                    "required": ["issue_key", "assignee"]
                }
            ),
            MCPTool(
                name="analyze_workload",
                description="Analyze team workload distribution",
                input_schema={
                    "type": "object",
                    "properties": {
                        "project_key": {"type": "string", "description": "Project key"},
                        "include_completed": {"type": "boolean", "default": False}
                    },
                    "required": ["project_key"]
                }
            )
        ]
        
        return {"tools": [asdict(tool) for tool in tools]}
    
    async def _handle_call_tool(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle tool call request"""
        tool_name = params.get("name")
        arguments = params.get("arguments", {})
        
        # Route to appropriate tool handler
        tool_handlers = {
            "fetch_issues": self._tool_fetch_issues,
            "fetch_project": self._tool_fetch_project,
            "update_issue": self._tool_update_issue,
            "assign_issue": self._tool_assign_issue,
            "analyze_workload": self._tool_analyze_workload
        }
        
        if tool_name in tool_handlers:
            result = await tool_handlers[tool_name](arguments)
            return {"content": [{"type": "text", "text": json.dumps(result, indent=2)}]}
        else:
            raise ValueError(f"Unknown tool: {tool_name}")
    
    async def _handle_list_resources(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle list resources request"""
        resources = [
            MCPResource(
                uri="jira://issues",
                name="JIRA Issues",
                description="Stream of JIRA issues",
                mime_type="application/json"
            ),
            MCPResource(
                uri="jira://projects",
                name="JIRA Projects", 
                description="JIRA project information",
                mime_type="application/json"
            ),
            MCPResource(
                uri="jira://workload",
                name="Team Workload",
                description="Team workload analysis data",
                mime_type="application/json"
            )
        ]
        
        return {"resources": [asdict(resource) for resource in resources]}
    
    async def _handle_read_resource(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle read resource request"""
        uri = params.get("uri")
        
        if uri == "jira://issues":
            # Stream recent issues
            issues = await self._tool_fetch_issues({"max_results": 50})
            return {"contents": [{"uri": uri, "mimeType": "application/json", "text": json.dumps(issues)}]}
        elif uri == "jira://projects":
            # List all projects
            projects = await self.jira_client.get("project")
            return {"contents": [{"uri": uri, "mimeType": "application/json", "text": json.dumps(projects)}]}
        elif uri.startswith("jira://workload/"):
            # Project-specific workload
            project_key = uri.split("/")[-1]
            workload = await self._tool_analyze_workload({"project_key": project_key})
            return {"contents": [{"uri": uri, "mimeType": "application/json", "text": json.dumps(workload)}]}
        else:
            raise ValueError(f"Unknown resource: {uri}")
    
    # Tool implementations
    async def _tool_fetch_issues(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch JIRA issues tool implementation"""
        # Build JQL query
        jql_parts = []
        
        if args.get("project_keys"):
            projects = ", ".join(args["project_keys"])
            jql_parts.append(f"project IN ({projects})")
        
        if args.get("assignee"):
            jql_parts.append(f"assignee = '{args['assignee']}'")
        
        if args.get("status"):
            statuses = ", ".join([f"'{s}'" for s in args["status"]])
            jql_parts.append(f"status IN ({statuses})")
        
        # Use custom JQL if provided, otherwise build from filters
        jql = args.get("jql") or " AND ".join(jql_parts) or "order by created DESC"
        
        # Fetch issues
        params = {
            "jql": jql,
            "maxResults": min(args.get("max_results", 100), 500),
            "fields": [
                "summary", "status", "assignee", "priority", "created", 
                "updated", "description", "issueType", "project",
                "worklog", "timetracking", "components", "labels"
            ]
        }
        
        response = await self.jira_client.get("search", params)
        
        # Transform response
        issues = []
        for issue in response.get("issues", []):
            fields = issue.get("fields", {})
            issues.append({
                "key": issue.get("key"),
                "id": issue.get("id"),
                "summary": fields.get("summary"),
                "status": fields.get("status", {}).get("name"),
                "assignee": fields.get("assignee", {}).get("displayName") if fields.get("assignee") else None,
                "assignee_id": fields.get("assignee", {}).get("accountId") if fields.get("assignee") else None,
                "priority": fields.get("priority", {}).get("name"),
                "issue_type": fields.get("issuetype", {}).get("name"),
                "project_key": fields.get("project", {}).get("key"),
                "created": fields.get("created"),
                "updated": fields.get("updated"),
                "description": fields.get("description"),
                "time_estimate": fields.get("timetracking", {}).get("originalEstimateSeconds"),
                "time_spent": fields.get("timetracking", {}).get("timeSpentSeconds"),
                "remaining_estimate": fields.get("timetracking", {}).get("remainingEstimateSeconds")
            })
        
        return {
            "issues": issues,
            "total": response.get("total", 0),
            "start_at": response.get("startAt", 0),
            "max_results": response.get("maxResults", 0),
            "query": jql
        }
    
    async def _tool_fetch_project(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch JIRA project tool implementation"""
        project_key = args["project_key"]
        
        # Fetch project info
        project = await self.jira_client.get(f"project/{project_key}")
        
        # Fetch project users
        try:
            users_response = await self.jira_client.get(f"user/assignable/search", {
                "project": project_key,
                "maxResults": 100
            })
            users = [
                {
                    "account_id": user.get("accountId"),
                    "display_name": user.get("displayName"),
                    "email": user.get("emailAddress"),
                    "active": user.get("active", True)
                }
                for user in users_response
            ]
        except Exception as e:
            logger.warning(f"Could not fetch project users: {e}")
            users = []
        
        return {
            "key": project.get("key"),
            "id": project.get("id"),
            "name": project.get("name"),
            "description": project.get("description"),
            "lead": {
                "account_id": project.get("lead", {}).get("accountId"),
                "display_name": project.get("lead", {}).get("displayName")
            } if project.get("lead") else None,
            "project_type": project.get("projectTypeKey"),
            "url": project.get("self"),
            "users": users,
            "issue_types": [
                {
                    "id": it.get("id"),
                    "name": it.get("name"),
                    "description": it.get("description")
                }
                for it in project.get("issueTypes", [])
            ]
        }
    
    async def _tool_update_issue(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Update JIRA issue tool implementation"""
        issue_key = args["issue_key"]
        fields = args["fields"]
        notify_users = args.get("notify_users", True)
        
        # Update issue
        await self.jira_client.put(f"issue/{issue_key}", {
            "fields": fields,
            "notifyUsers": notify_users
        })
        
        return {"success": True, "issue_key": issue_key, "updated_fields": list(fields.keys())}
    
    async def _tool_assign_issue(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Assign JIRA issue tool implementation"""
        issue_key = args["issue_key"]
        assignee = args["assignee"]
        comment = args.get("comment")
        
        # Assign issue
        await self.jira_client.put(f"issue/{issue_key}/assignee", {
            "accountId": assignee
        })
        
        # Add comment if provided
        if comment:
            await self.jira_client.post(f"issue/{issue_key}/comment", {
                "body": comment
            })
        
        return {"success": True, "issue_key": issue_key, "assignee": assignee}
    
    async def _tool_analyze_workload(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze workload tool implementation"""
        project_key = args["project_key"]
        include_completed = args.get("include_completed", False)
        
        # Build JQL for active issues
        jql = f"project = {project_key}"
        if not include_completed:
            jql += " AND status not in (Done, Closed, Resolved)"
        
        # Fetch issues for analysis
        issues_data = await self._tool_fetch_issues({
            "jql": jql,
            "max_results": 500
        })
        
        # Analyze workload by user
        user_workload = {}
        total_issues = 0
        total_estimate = 0
        
        for issue in issues_data["issues"]:
            assignee = issue.get("assignee_id")
            assignee_name = issue.get("assignee", "Unassigned")
            
            if assignee not in user_workload:
                user_workload[assignee] = {
                    "assignee_id": assignee,
                    "assignee_name": assignee_name,
                    "issue_count": 0,
                    "total_estimate_hours": 0,
                    "issues": []
                }
            
            estimate_seconds = issue.get("time_estimate", 0) or 0
            estimate_hours = estimate_seconds / 3600 if estimate_seconds else 0
            
            user_workload[assignee]["issue_count"] += 1
            user_workload[assignee]["total_estimate_hours"] += estimate_hours
            user_workload[assignee]["issues"].append({
                "key": issue["key"],
                "summary": issue["summary"],
                "priority": issue["priority"],
                "estimate_hours": estimate_hours
            })
            
            total_issues += 1
            total_estimate += estimate_hours
        
        # Calculate workload distribution
        workload_analysis = list(user_workload.values())
        avg_estimate = total_estimate / len(workload_analysis) if workload_analysis else 0
        
        # Identify bottlenecks (users with >150% of average workload)
        bottlenecks = [
            user for user in workload_analysis 
            if user["total_estimate_hours"] > avg_estimate * 1.5
        ]
        
        # Identify underutilized (users with <50% of average workload)
        underutilized = [
            user for user in workload_analysis 
            if user["total_estimate_hours"] < avg_estimate * 0.5 and user["issue_count"] > 0
        ]
        
        return {
            "project_key": project_key,
            "total_issues": total_issues,
            "total_estimate_hours": total_estimate,
            "average_estimate_per_user": avg_estimate,
            "individual_workloads": workload_analysis,
            "bottlenecks": bottlenecks,
            "underutilized": underutilized,
            "workload_variance": max([u["total_estimate_hours"] for u in workload_analysis] + [0]) - min([u["total_estimate_hours"] for u in workload_analysis] + [0]) if workload_analysis else 0,
            "analysis_timestamp": datetime.now().isoformat()
        }


class JIRAAPIClient:
    """JIRA REST API client for MCP server"""
    
    def __init__(self):
        self.base_url = settings.jira.base_url
        self.auth = (settings.jira.username, settings.jira.api_token)
        self.timeout = settings.jira.timeout
        self.session = None
    
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = httpx.AsyncClient(
            auth=self.auth,
            timeout=self.timeout,
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "User-Agent": "JIRA-MCP-Server/1.0"
            }
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.aclose()
    
    async def get(self, endpoint: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        """Make GET request"""
        if not self.session:
            async with self:
                return await self.get(endpoint, params)
        
        url = f"{self.base_url}/rest/api/3/{endpoint}"
        try:
            response = await self.session.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"JIRA API error {e.response.status_code}: {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"JIRA API request failed: {e}")
            raise
    
    async def post(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Make POST request"""
        if not self.session:
            async with self:
                return await self.post(endpoint, data)
        
        url = f"{self.base_url}/rest/api/3/{endpoint}"
        try:
            response = await self.session.post(url, json=data)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"JIRA API error {e.response.status_code}: {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"JIRA API request failed: {e}")
            raise
    
    async def put(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Make PUT request"""
        if not self.session:
            async with self:
                return await self.put(endpoint, data)
        
        url = f"{self.base_url}/rest/api/3/{endpoint}"
        try:
            response = await self.session.put(url, json=data)
            response.raise_for_status()
            return response.json() if response.content else {}
        except httpx.HTTPStatusError as e:
            logger.error(f"JIRA API error {e.response.status_code}: {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"JIRA API request failed: {e}")
            raise
    
    async def close(self):
        """Close the session"""
        if self.session:
            await self.session.aclose()
            self.session = None