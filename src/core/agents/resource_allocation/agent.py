"""
Resource Allocation Agent - Main AI-powered agent implementation
Combines AI reasoning with business logic for intelligent resource allocation
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from loguru import logger
import asyncio

from src.core.agents.base.agent_base import BaseJIRAAgent
from src.core.agents.base.mcp_protocol import MCPTool, ToolType, AgentStatus, MCPRequest, MCPResponse
from src.core.agents.resource_allocation.llm_interface import MistralLLMInterface
from src.core.agents.resource_allocation.decision_engine import (
    ResourceAllocationDecisionEngine, 
    AllocationDecision,
    AllocationDecisionType,
    UrgencyLevel
)
from src.infrastructure.database.models.database import ResourceAllocation, AllocationStatus, JIRATask, Developer
from src.infrastructure.database.models.schemas import AllocationSuggestion, WorkloadAnalysisResponse
from src.infrastructure.config.database import get_db
from src.infrastructure.config.settings import settings


class ResourceAllocationAgent(BaseJIRAAgent):
    """
    Resource Allocation Agent - Core AI Decision Maker
    
    Responsibilities:
    - Analyze JIRA project data and team workloads
    - Generate AI-powered allocation suggestions using Mistral 7B
    - Apply business rules and decision logic
    - Create allocation suggestions for management review
    - Track allocation outcomes for continuous improvement
    """
    
    def __init__(self):
        super().__init__(
            agent_id="resource_allocation_agent",
            agent_name="Resource Allocation Agent",
            description="AI-powered resource allocation decision maker using Mistral 7B"
        )
        
        self.llm_interface = MistralLLMInterface()
        self.decision_engine = ResourceAllocationDecisionEngine()
        self.analysis_stats = {
            "total_analyses": 0,
            "suggestions_generated": 0,
            "avg_processing_time_ms": 0,
            "successful_analyses": 0,
            "failed_analyses": 0
        }
        
        # Coordinator references for inter-agent communication
        self.jira_agent_id = "jira_connector"
        self.notification_agent_id = "notification_agent"
    
    async def _initialize_agent_specific(self):
        """Initialize AI model and decision engine"""
        try:
            logger.info("Initializing Resource Allocation Agent...")
            
            # Initialize AI model
            logger.info("Loading Mistral 7B model...")
            model_loaded = await self.llm_interface.initialize()
            if not model_loaded:
                raise RuntimeError("Failed to load AI model")
            
            # Register allocation tools
            self._register_allocation_tools()
            
            # Register message handlers
            self._register_message_handlers()
            
            logger.info("✅ Resource Allocation Agent initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Resource Allocation Agent: {e}")
            raise
    
    async def _shutdown_agent_specific(self):
        """Shutdown AI model and cleanup resources"""
        logger.info("Shutting down Resource Allocation Agent...")
        
        try:
            await self.llm_interface.shutdown()
            logger.info("✅ AI model resources cleaned up")
        except Exception as e:
            logger.error(f"Error during AI model cleanup: {e}")
    
    def _register_allocation_tools(self):
        """Register resource allocation tools"""
        tools = [
            MCPTool(
                name="analyze_project_workload",
                tool_type=ToolType.AI_INFERENCE,
                description="Analyze project workload and generate allocation suggestions",
                parameters={
                    "project_key": {"type": "string", "required": True},
                    "include_completed": {"type": "boolean", "default": False},
                    "force_refresh": {"type": "boolean", "default": False}
                },
                timeout_seconds=60  # AI processing can take time
            ),
            MCPTool(
                name="generate_allocation_suggestions",
                tool_type=ToolType.AI_INFERENCE,
                description="Generate specific allocation suggestions for given workload data",
                parameters={
                    "workload_data": {"type": "object", "required": True},
                    "project_context": {"type": "object", "required": True},
                    "urgency_level": {"type": "string", "default": "medium"}
                },
                timeout_seconds=45
            ),
            MCPTool(
                name="evaluate_allocation_suggestion",
                tool_type=ToolType.AI_INFERENCE,
                description="Evaluate and score an allocation suggestion",
                parameters={
                    "suggestion": {"type": "object", "required": True},
                    "current_workload": {"type": "object", "required": True}
                },
                timeout_seconds=20
            ),
            MCPTool(
                name="create_allocation_record",
                tool_type=ToolType.DATABASE_QUERY,
                description="Create allocation suggestion record in database",
                parameters={
                    "allocation_data": {"type": "object", "required": True}
                },
                timeout_seconds=10
            )
        ]
        
        for tool in tools:
            self.register_tool(tool)
        
        logger.info(f"Registered {len(tools)} allocation tools")
    
    def _register_message_handlers(self):
        """Register message handlers for allocation operations"""
        handlers = {
            "trigger_workload_analysis": self._handle_trigger_workload_analysis,
            "generate_suggestions": self._handle_generate_suggestions,
            "evaluate_suggestion": self._handle_evaluate_suggestion,
            "get_allocation_stats": self._handle_get_allocation_stats,
            "get_ai_model_status": self._handle_get_ai_model_status,
            "process_manager_feedback": self._handle_process_manager_feedback
        }
        
        for method, handler in handlers.items():
            self.register_message_handler(method, handler)
        
        logger.info(f"Registered {len(handlers)} message handlers")
    
    async def _execute_agent_tool(self, tool: MCPTool, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute resource allocation specific tools"""
        tool_name = tool.name
        
        try:
            if tool_name == "analyze_project_workload":
                return await self._execute_analyze_project_workload(params)
            elif tool_name == "generate_allocation_suggestions":
                return await self._execute_generate_allocation_suggestions(params)
            elif tool_name == "evaluate_allocation_suggestion":
                return await self._execute_evaluate_allocation_suggestion(params)
            elif tool_name == "create_allocation_record":
                return await self._execute_create_allocation_record(params)
            else:
                raise ValueError(f"Unknown tool: {tool_name}")
                
        except Exception as e:
            logger.error(f"Tool execution failed for {tool_name}: {e}")
            self.analysis_stats["failed_analyses"] += 1
            raise
    
    # Tool Execution Methods
    async def _execute_analyze_project_workload(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute complete project workload analysis"""
        start_time = datetime.now()
        analysis_id = f"analysis_{start_time.timestamp()}"
        
        try:
            project_key = params["project_key"]
            include_completed = params.get("include_completed", False)
            force_refresh = params.get("force_refresh", False)
            
            logger.info(f"Starting workload analysis for project: {project_key}")
            
            # Step 1: Get workload data from JIRA Connector
            workload_data = await self._fetch_workload_data(project_key, include_completed)
            
            # Step 2: Analyze workload distribution using decision engine
            workload_analysis = self.decision_engine.analyze_workload_distribution(workload_data)
            
            # Step 3: Generate AI suggestions using Mistral 7B
            ai_suggestions = await self.llm_interface.generate_allocation_suggestion(
                workload_data, {"project_key": project_key}
            )
            
            # Step 4: Generate specific decisions using decision engine
            project_issues = await self._fetch_project_issues(project_key)
            allocation_decisions = self.decision_engine.generate_allocation_decisions(
                workload_analysis, project_issues, ai_suggestions
            )
            
            # Step 5: Convert decisions to suggestions and store in database
            suggestions = []
            for decision in allocation_decisions:
                suggestion_data = await self._create_allocation_suggestion(decision, project_key)
                if suggestion_data:
                    suggestions.append(suggestion_data)
            
            # Step 6: Calculate metrics and summary
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            # Update statistics
            self.analysis_stats["total_analyses"] += 1
            self.analysis_stats["successful_analyses"] += 1
            self.analysis_stats["suggestions_generated"] += len(suggestions)
            
            # Update average processing time
            prev_avg = self.analysis_stats["avg_processing_time_ms"]
            total_analyses = self.analysis_stats["total_analyses"]
            self.analysis_stats["avg_processing_time_ms"] = (
                (prev_avg * (total_analyses - 1) + processing_time) / total_analyses
            )
            
            # Create analysis response
            response = WorkloadAnalysisResponse(
                analysis_id=analysis_id,
                total_issues=workload_data.get("total_issues", 0),
                active_issues=len([i for i in project_issues if i.get("status") not in ["Done", "Closed"]]),
                suggestions_count=len(suggestions),
                processing_time_ms=processing_time,
                suggestions=[AllocationSuggestion(**s) for s in suggestions],
                workload_distribution={
                    w["assignee"]: w["story_points"] 
                    for w in workload_data.get("individual_workloads", [])
                },
                bottlenecks=workload_analysis["issues"]["overloaded_members"],
                recommendations=ai_suggestions.get("recommendations", [])
            )
            
            logger.info(f"✅ Workload analysis completed in {processing_time}ms - {len(suggestions)} suggestions generated")
            
            return response.dict()
            
        except Exception as e:
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            self.analysis_stats["failed_analyses"] += 1
            logger.error(f"❌ Workload analysis failed after {processing_time}ms: {e}")
            raise
    
    async def _execute_generate_allocation_suggestions(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute allocation suggestion generation"""
        workload_data = params["workload_data"]
        project_context = params["project_context"]
        urgency_level = params.get("urgency_level", "medium")
        
        # Generate AI suggestions
        ai_suggestions = await self.llm_interface.generate_allocation_suggestion(
            workload_data, project_context
        )
        
        # Apply business rules
        workload_analysis = self.decision_engine.analyze_workload_distribution(workload_data)
        
        return {
            "ai_suggestions": ai_suggestions,
            "workload_analysis": workload_analysis,
            "urgency_level": urgency_level
        }
    
    async def _execute_evaluate_allocation_suggestion(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute allocation suggestion evaluation"""
        suggestion = params["suggestion"]
        current_workload = params["current_workload"]
        
        # Use decision engine to evaluate
        # This is a simplified evaluation - could be enhanced with ML
        
        confidence = suggestion.get("confidence_score", 0.5)
        allocation_type = suggestion.get("allocation_type", "unknown")
        
        # Adjust confidence based on current workload situation
        if current_workload.get("workload_variance", 0) > 15:
            confidence += 0.1  # Higher confidence when variance is high
        
        if allocation_type == "reassign" and current_workload.get("bottlenecks", []):
            confidence += 0.15  # Higher confidence for reassigning from bottlenecks
        
        confidence = min(1.0, max(0.0, confidence))
        
        return {
            "evaluated_confidence": confidence,
            "recommendation": "accept" if confidence > 0.7 else "review" if confidence > 0.5 else "reject",
            "evaluation_factors": {
                "workload_variance": current_workload.get("workload_variance", 0),
                "bottlenecks_present": len(current_workload.get("bottlenecks", [])),
                "allocation_type": allocation_type
            }
        }
    
    async def _execute_create_allocation_record(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute allocation record creation"""
        allocation_data = params["allocation_data"]
        
        db = next(get_db())
        
        try:
            # Create allocation record
            allocation = ResourceAllocation(
                allocation_type=allocation_data.get("allocation_type", "unknown"),
                confidence_score=allocation_data.get("confidence_score", 0.5),
                reasoning=allocation_data.get("reasoning", ""),
                status=AllocationStatus.SUGGESTED,
                model_version=self.llm_interface.model_name,
                processing_time_ms=allocation_data.get("processing_time_ms", 0)
            )
            
            # Add task and assignee references if available
            if "task_id" in allocation_data:
                allocation.task_id = allocation_data["task_id"]
            if "current_assignee_id" in allocation_data:
                allocation.current_assignee_id = allocation_data["current_assignee_id"]
            if "suggested_assignee_id" in allocation_data:
                allocation.suggested_assignee_id = allocation_data["suggested_assignee_id"]
            
            db.add(allocation)
            db.commit()
            db.refresh(allocation)
            
            return {
                "allocation_id": allocation.allocation_id,
                "created_at": allocation.suggested_at.isoformat(),
                "status": allocation.status
            }
            
        finally:
            db.close()
    
    # Message Handlers
    async def _handle_trigger_workload_analysis(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle workload analysis trigger"""
        return await self._execute_analyze_project_workload(params)
    
    async def _handle_generate_suggestions(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle suggestion generation request"""
        return await self._execute_generate_allocation_suggestions(params)
    
    async def _handle_evaluate_suggestion(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle suggestion evaluation request"""
        return await self._execute_evaluate_allocation_suggestion(params)
    
    async def _handle_get_allocation_stats(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle allocation statistics request"""
        return {
            "analysis_stats": self.analysis_stats,
            "decision_stats": self.decision_engine.get_decision_statistics(),
            "agent_status": self.status.value
        }
    
    async def _handle_get_ai_model_status(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle AI model status request"""
        return self.llm_interface.get_model_status()
    
    async def _handle_process_manager_feedback(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle manager feedback on allocation suggestions"""
        allocation_id = params.get("allocation_id")
        feedback = params.get("feedback")  # "accepted", "rejected", "modified"
        comments = params.get("comments", "")
        
        db = next(get_db())
        
        try:
            allocation = db.query(ResourceAllocation).filter(
                ResourceAllocation.allocation_id == allocation_id
            ).first()
            
            if allocation:
                # Update allocation status
                if feedback == "accepted":
                    allocation.status = AllocationStatus.ACCEPTED
                elif feedback == "rejected":
                    allocation.status = AllocationStatus.REJECTED
                
                allocation.reviewed_at = datetime.now()
                allocation.manager_feedback = comments
                
                if feedback == "accepted":
                    allocation.acceptance_reason = comments
                
                db.commit()
                
                # Learn from feedback for future improvements
                # This could feed into ML model training
                logger.info(f"Manager feedback received for {allocation_id}: {feedback}")
                
                return {
                    "feedback_processed": True,
                    "allocation_id": allocation_id,
                    "new_status": allocation.status
                }
            else:
                return {"error": "Allocation not found"}
                
        finally:
            db.close()
    
    # Helper Methods
    async def _fetch_workload_data(self, project_key: str, include_completed: bool = False) -> Dict[str, Any]:
        """Fetch workload data from JIRA Connector Agent"""
        # This would use the coordinator to communicate with JIRA agent
        # For now, simulate the data structure
        
        # In real implementation, this would be:
        # workload_data = await self.coordinator.send_message_to_agent(
        #     self.jira_agent_id, "analyze_workload", {"project_key": project_key}
        # )
        
        # Placeholder for demonstration
        return {
            "project_key": project_key,
            "total_issues": 25,
            "individual_workloads": [
                {"assignee": "john.doe", "story_points": 18.0, "total_issues": 6, "avg_complexity": 3.2},
                {"assignee": "jane.smith", "story_points": 8.0, "total_issues": 3, "avg_complexity": 2.1},
                {"assignee": "bob.wilson", "story_points": 22.0, "total_issues": 7, "avg_complexity": 3.8}
            ],
            "bottlenecks": ["bob.wilson"],
            "underutilized": ["jane.smith"],
            "workload_variance": 18.5
        }
    
    async def _fetch_project_issues(self, project_key: str) -> List[Dict[str, Any]]:
        """Fetch project issues from JIRA Connector Agent"""
        # Placeholder for demonstration
        return [
            {
                "key": f"{project_key}-123",
                "summary": "Implement user authentication",
                "priority": "High",
                "assignee": "john.doe",
                "status": "In Progress",
                "story_points": 5,
                "complexity": 4,
                "required_skills": ["backend", "security"]
            },
            {
                "key": f"{project_key}-124", 
                "summary": "Fix login bug",
                "priority": "Critical",
                "assignee": "bob.wilson",
                "status": "Open",
                "story_points": 2,
                "complexity": 2,
                "due_date": (datetime.now() - timedelta(days=1)).isoformat()
            }
        ]
    
    async def _create_allocation_suggestion(
        self, 
        decision: AllocationDecision, 
        project_key: str
    ) -> Optional[Dict[str, Any]]:
        """Create allocation suggestion from decision"""
        
        if decision.decision_type == AllocationDecisionType.NO_ACTION:
            return None
        
        suggestion = {
            "allocation_type": decision.decision_type.value,
            "confidence_score": decision.confidence,
            "reasoning": decision.reasoning,
            "task_key": decision.issue_key,
            "current_assignee": decision.current_assignee,
            "suggested_assignee": decision.suggested_assignee,
            "expected_impact": decision.expected_impact
        }
        
        # Store in database
        allocation_record = await self._execute_create_allocation_record({
            "allocation_data": {
                **suggestion,
                "processing_time_ms": 0  # Decision engine processing is fast
            }
        })
        
        suggestion["allocation_id"] = allocation_record["allocation_id"]
        
        return suggestion
    
    def get_enhanced_status(self) -> Dict[str, Any]:
        """Get enhanced status with AI-specific information"""
        base_status = super().get_enhanced_status()
        base_status.update({
            "ai_model_loaded": self.llm_interface.model_loaded,
            "model_name": self.llm_interface.model_name,
            "analysis_stats": self.analysis_stats,
            "decision_engine_ready": True
        })
        return base_status


# Factory function for creating Resource Allocation Agent
async def create_resource_allocation_agent() -> ResourceAllocationAgent:
    """Create and initialize Resource Allocation Agent"""
    agent = ResourceAllocationAgent()
    
    success = await agent.initialize()
    if not success:
        raise RuntimeError("Failed to initialize Resource Allocation Agent")
    
    return agent