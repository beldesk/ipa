#!/usr/bin/env python3
"""
Test script for JIRA MCP Server integration
Validates the MCP Server functionality and client communication
"""

import asyncio
import sys
import os
from pathlib import Path
from typing import Dict, Any
from loguru import logger

# Add app directory to Python path
app_dir = Path(__file__).parent / "app"
sys.path.insert(0, str(app_dir))

from src.core.protocols.mcp.jira.server import JIRAMCPServer
from src.core.protocols.mcp.jira.client import JIRAMCPClient, JIRAMCPClientContext
from src.core.agents.jira_connector.agent import JIRAConnectorAgent
from src.infrastructure.config.settings import settings


class MCPIntegrationTester:
    """Test suite for MCP integration"""
    
    def __init__(self):
        self.server = None
        self.client = None
        self.agent = None
        self.test_results = []
    
    async def run_all_tests(self) -> bool:
        """Run all MCP integration tests"""
        logger.info("🚀 Starting JIRA MCP Server Integration Tests")
        
        try:
            # Test 1: Server startup and health
            await self.test_server_startup()
            
            # Test 2: Client connection
            await self.test_client_connection()
            
            # Test 3: MCP protocol communication
            await self.test_mcp_protocol()
            
            # Test 4: JIRA tools functionality
            await self.test_jira_tools()
            
            # Test 5: Agent integration
            await self.test_agent_integration()
            
            # Test 6: Resource access
            await self.test_resource_access()
            
            # Cleanup
            await self.cleanup()
            
            # Summary
            self.print_test_summary()
            
            return all(result["success"] for result in self.test_results)
            
        except Exception as e:
            logger.error(f"❌ Test suite failed: {e}")
            await self.cleanup()
            return False
    
    async def test_server_startup(self):
        """Test 1: Server startup and health check"""
        logger.info("📋 Test 1: Server startup and health check")
        
        try:
            # Create and start server
            self.server = JIRAMCPServer()
            success = await self.server.start()
            
            if success and self.server.is_running:
                logger.info("✅ Server started successfully")
                self.test_results.append({
                    "test": "server_startup",
                    "success": True,
                    "message": "Server started and health check passed"
                })
            else:
                raise Exception("Server failed to start or health check failed")
                
        except Exception as e:
            logger.error(f"❌ Server startup failed: {e}")
            self.test_results.append({
                "test": "server_startup",
                "success": False,
                "error": str(e)
            })
    
    async def test_client_connection(self):
        """Test 2: Client connection to server"""
        logger.info("📋 Test 2: Client connection")
        
        try:
            # Create and connect client
            self.client = JIRAMCPClient("test-client")
            success = await self.client.connect(self.server)
            
            if success and self.client.is_connected:
                logger.info("✅ Client connected successfully")
                self.test_results.append({
                    "test": "client_connection",
                    "success": True,
                    "message": "Client connected and initialized"
                })
            else:
                raise Exception("Client failed to connect")
                
        except Exception as e:
            logger.error(f"❌ Client connection failed: {e}")
            self.test_results.append({
                "test": "client_connection",
                "success": False,
                "error": str(e)
            })
    
    async def test_mcp_protocol(self):
        """Test 3: MCP protocol communication"""
        logger.info("📋 Test 3: MCP protocol communication")
        
        try:
            # Test ping
            ping_result = await self.client.ping()
            if not ping_result:
                raise Exception("Ping failed")
            
            # Test list tools
            tools = await self.client.list_tools()
            if not tools or len(tools) == 0:
                raise Exception("No tools found")
            
            # Test list resources
            resources = await self.client.list_resources()
            if not resources or len(resources) == 0:
                raise Exception("No resources found")
            
            logger.info(f"✅ Protocol communication successful - {len(tools)} tools, {len(resources)} resources")
            self.test_results.append({
                "test": "mcp_protocol",
                "success": True,
                "message": f"Protocol working - {len(tools)} tools, {len(resources)} resources",
                "details": {
                    "tools": [tool["name"] for tool in tools],
                    "resources": [res["uri"] for res in resources]
                }
            })
            
        except Exception as e:
            logger.error(f"❌ MCP protocol test failed: {e}")
            self.test_results.append({
                "test": "mcp_protocol",
                "success": False,
                "error": str(e)
            })
    
    async def test_jira_tools(self):
        """Test 4: JIRA tools functionality"""
        logger.info("📋 Test 4: JIRA tools functionality")
        
        try:
            # Note: This test requires valid JIRA credentials and will be skipped in mock mode
            if not self._has_valid_jira_config():
                logger.warning("⚠️  Skipping JIRA tools test - no valid JIRA configuration")
                self.test_results.append({
                    "test": "jira_tools",
                    "success": True,
                    "message": "Skipped - no JIRA configuration (mock mode)",
                    "skipped": True
                })
                return
            
            # Test fetch issues (with minimal query)
            issues_result = await self.client.fetch_issues(max_results=1)
            if not isinstance(issues_result, dict) or "issues" not in issues_result:
                raise Exception("Invalid issues response format")
            
            logger.info(f"✅ JIRA tools test passed - fetched {len(issues_result.get('issues', []))} issues")
            self.test_results.append({
                "test": "jira_tools",
                "success": True,
                "message": f"JIRA tools working - {len(issues_result.get('issues', []))} issues fetched",
                "details": {
                    "total_issues": issues_result.get("total", 0),
                    "query": issues_result.get("query", "")
                }
            })
            
        except Exception as e:
            logger.error(f"❌ JIRA tools test failed: {e}")
            self.test_results.append({
                "test": "jira_tools",
                "success": False,
                "error": str(e),
                "note": "This may be expected if JIRA credentials are not configured"
            })
    
    async def test_agent_integration(self):
        """Test 5: Agent integration with MCP"""
        logger.info("📋 Test 5: Agent integration")
        
        try:
            # Create JIRA Connector Agent (which should use MCP internally)
            self.agent = JIRAConnectorAgent()
            success = await self.agent.initialize()
            
            if not success:
                raise Exception("Agent initialization failed")
            
            # Test agent status
            status = self.agent.get_enhanced_status()
            if status["status"] != "idle":
                raise Exception(f"Agent not in expected state: {status['status']}")
            
            logger.info("✅ Agent integration successful")
            self.test_results.append({
                "test": "agent_integration",
                "success": True,
                "message": "Agent initialized and integrated with MCP",
                "details": {
                    "agent_status": status["status"],
                    "tools_count": status.get("tools_count", 0)
                }
            })
            
        except Exception as e:
            logger.error(f"❌ Agent integration test failed: {e}")
            self.test_results.append({
                "test": "agent_integration",
                "success": False,
                "error": str(e)
            })
    
    async def test_resource_access(self):
        """Test 6: Resource access"""
        logger.info("📋 Test 6: Resource access")
        
        try:
            # Test reading issues resource
            issues_stream = await self.client.get_issues_stream()
            if not isinstance(issues_stream, dict):
                raise Exception("Invalid issues stream format")
            
            # Test reading projects resource
            projects_info = await self.client.get_projects_info()
            if not isinstance(projects_info, dict):
                raise Exception("Invalid projects info format")
            
            logger.info("✅ Resource access test passed")
            self.test_results.append({
                "test": "resource_access",
                "success": True,
                "message": "Resources accessible via MCP",
                "details": {
                    "issues_stream": "accessible",
                    "projects_info": "accessible"
                }
            })
            
        except Exception as e:
            logger.error(f"❌ Resource access test failed: {e}")
            self.test_results.append({
                "test": "resource_access",
                "success": False,
                "error": str(e)
            })
    
    def _has_valid_jira_config(self) -> bool:
        """Check if valid JIRA configuration is available"""
        try:
            return (
                hasattr(settings, 'jira') and
                settings.jira.base_url and
                settings.jira.username and
                settings.jira.api_token and
                not settings.jira.api_token.startswith('your-')
            )
        except:
            return False
    
    async def cleanup(self):
        """Cleanup resources"""
        logger.info("🧹 Cleaning up test resources")
        
        try:
            if self.agent:
                await self.agent.shutdown()
            
            if self.client:
                await self.client.disconnect()
            
            if self.server:
                await self.server.stop()
                
        except Exception as e:
            logger.error(f"Cleanup error: {e}")
    
    def print_test_summary(self):
        """Print test results summary"""
        logger.info("📊 Test Results Summary")
        logger.info("=" * 50)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results if result["success"])
        failed_tests = total_tests - passed_tests
        
        for result in self.test_results:
            status = "✅ PASS" if result["success"] else "❌ FAIL"
            test_name = result["test"].replace("_", " ").title()
            
            if result.get("skipped"):
                status = "⏭️  SKIP"
            
            logger.info(f"{status} | {test_name}")
            
            if "message" in result:
                logger.info(f"      {result['message']}")
            
            if "error" in result:
                logger.info(f"      Error: {result['error']}")
        
        logger.info("=" * 50)
        logger.info(f"Total: {total_tests} | Passed: {passed_tests} | Failed: {failed_tests}")
        
        if failed_tests == 0:
            logger.info("🎉 All tests passed! JIRA MCP Server integration is working correctly.")
        else:
            logger.warning(f"⚠️  {failed_tests} test(s) failed. Please check the errors above.")


async def main():
    """Main test entry point"""
    # Configure logging
    logger.remove()
    logger.add(
        sys.stdout,
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
        level="INFO"
    )
    
    # Run tests
    tester = MCPIntegrationTester()
    success = await tester.run_all_tests()
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    asyncio.run(main())