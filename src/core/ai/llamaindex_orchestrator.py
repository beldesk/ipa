"""
LlamaIndex-Enhanced System Orchestrator
Integrates RAG capabilities for intelligent agent coordination and context-aware decision making
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import asyncio
from loguru import logger
import json

# LlamaIndex imports
from llama_index.core import VectorStoreIndex, Document, ServiceContext, StorageContext
from llama_index.core.node_parser import SimpleNodeParser
from llama_index.core.query_engine import RetrieverQueryEngine
from llama_index.core.retrievers import VectorIndexRetriever
from llama_index.core.schema import NodeWithScore
from llama_index.llms.huggingface import HuggingFaceLLM
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.core.agent import ReActAgent
from llama_index.core.tools import FunctionTool
import chromadb

from src.core.orchestration.orchestrator import SystemOrchestrator
from src.core.agents.base.agent_base import AgentCoordinator
from src.core.agents.base.mcp_protocol import MCPRequest, MCPResponse
from src.infrastructure.config.settings import settings
from src.infrastructure.database.models.schemas import WorkloadAnalysisRequest, WorkloadAnalysisResponse


class LlamaIndexEnhancedOrchestrator(SystemOrchestrator):
    """
    Enhanced orchestrator with LlamaIndex for RAG-powered agent coordination
    
    New capabilities:
    - Context-aware decision making using historical data
    - Intelligent document retrieval for better suggestions
    - Multi-agent coordination with shared knowledge base
    - Advanced query understanding and response generation
    """
    
    def __init__(self):
        super().__init__()
        
        # LlamaIndex components
        self.service_context = None
        self.vector_index = None
        self.query_engine = None
        self.react_agent = None
        self.chroma_client = None
        self.vector_store = None
        
        # Knowledge base for historical data
        self.knowledge_documents = []
        self.context_cache = {}
        
        # RAG-enhanced statistics
        self.rag_stats = {
            "documents_indexed": 0,
            "queries_processed": 0,
            "context_retrievals": 0,
            "agent_interactions": 0
        }
    
    async def initialize(self) -> bool:
        """Initialize with LlamaIndex components"""
        try:
            logger.info("🚀 Initializing LlamaIndex-Enhanced Orchestrator...")
            
            # Initialize base orchestrator
            base_success = await super().initialize()
            if not base_success:
                return False
            
            # Setup LlamaIndex components
            await self._setup_llamaindex()
            
            # Initialize knowledge base
            await self._initialize_knowledge_base()
            
            # Setup RAG-enhanced agents
            await self._setup_rag_agents()
            
            logger.info("✅ LlamaIndex-Enhanced Orchestrator initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize LlamaIndex orchestrator: {e}")
            return False
    
    async def _setup_llamaindex(self):
        """Setup LlamaIndex components"""
        try:
            logger.info("Setting up LlamaIndex components...")
            
            # Initialize Chroma vector store
            self.chroma_client = chromadb.PersistentClient(path="./data/chroma_db")
            chroma_collection = self.chroma_client.get_or_create_collection("jira_knowledge")
            self.vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
            
            # Setup embedding model
            embed_model = HuggingFaceEmbedding(
                model_name="sentence-transformers/all-MiniLM-L6-v2"
            )
            
            # Setup LLM (using our Mistral model)
            llm = HuggingFaceLLM(
                model_name=settings.ai_model.model_name,
                tokenizer_name=settings.ai_model.model_name,
                context_window=4096,
                max_new_tokens=512,
                model_kwargs={"quantization_config": None if not settings.ai_model.quantization else "default"},
                tokenizer_kwargs={"trust_remote_code": True},
                device_map="auto"
            )
            
            # Create service context
            self.service_context = ServiceContext.from_defaults(
                llm=llm,
                embed_model=embed_model,
                node_parser=SimpleNodeParser.from_defaults(chunk_size=512, chunk_overlap=50)
            )
            
            # Create storage context
            storage_context = StorageContext.from_defaults(vector_store=self.vector_store)
            
            # Create vector index
            self.vector_index = VectorStoreIndex.from_documents(
                [], # Start with empty documents
                service_context=self.service_context,
                storage_context=storage_context
            )
            
            # Create query engine
            self.query_engine = self.vector_index.as_query_engine(
                similarity_top_k=5,
                response_mode="tree_summarize"
            )
            
            logger.info("✅ LlamaIndex components initialized")
            
        except Exception as e:
            logger.error(f"Failed to setup LlamaIndex: {e}")
            raise
    
    async def _initialize_knowledge_base(self):
        """Initialize knowledge base with historical data"""
        try:
            logger.info("Initializing knowledge base...")
            
            # Create initial documents from system knowledge
            initial_docs = [
                Document(
                    text="JIRA Resource Allocation System uses AI-powered agents for workload optimization. "
                         "The system analyzes team capacity, identifies bottlenecks, and suggests resource reallocation.",
                    metadata={"type": "system_info", "timestamp": datetime.now().isoformat()}
                ),
                Document(
                    text="Best practices for resource allocation: Balance workload variance below 15 story points, "
                         "match skills to tasks, prioritize critical issues, and maintain team member capacity under 150% of average.",
                    metadata={"type": "best_practices", "timestamp": datetime.now().isoformat()}
                ),
                Document(
                    text="Mistral 7B AI model provides reasoning for allocation decisions with confidence scores. "
                         "Higher confidence scores (>0.8) indicate more reliable suggestions.",
                    metadata={"type": "ai_model_info", "timestamp": datetime.now().isoformat()}
                )
            ]
            
            # Add documents to index
            for doc in initial_docs:
                self.vector_index.insert(doc)
                self.knowledge_documents.append(doc)
            
            self.rag_stats["documents_indexed"] = len(initial_docs)
            
            logger.info(f"✅ Knowledge base initialized with {len(initial_docs)} documents")
            
        except Exception as e:
            logger.error(f"Failed to initialize knowledge base: {e}")
            raise
    
    async def _setup_rag_agents(self):
        """Setup RAG-enhanced agent tools"""
        try:
            logger.info("Setting up RAG-enhanced agent tools...")
            
            # Define tools for the ReAct agent
            def query_knowledge_base(query: str) -> str:
                """Query the knowledge base for relevant information"""
                try:
                    response = self.query_engine.query(query)
                    self.rag_stats["queries_processed"] += 1
                    return str(response)
                except Exception as e:
                    return f"Error querying knowledge base: {e}"
            
            def get_historical_context(project_key: str, timeframe_days: int = 30) -> str:
                """Get historical context for a project"""
                try:
                    query = f"Historical data and patterns for project {project_key} in the last {timeframe_days} days"
                    response = self.query_engine.query(query)
                    self.rag_stats["context_retrievals"] += 1
                    return str(response)
                except Exception as e:
                    return f"Error retrieving historical context: {e}"
            
            def analyze_team_patterns(team_members: List[str]) -> str:
                """Analyze patterns for specific team members"""
                try:
                    members_str = ", ".join(team_members)
                    query = f"Performance patterns and workload history for team members: {members_str}"
                    response = self.query_engine.query(query)
                    return str(response)
                except Exception as e:
                    return f"Error analyzing team patterns: {e}"
            
            # Create function tools
            knowledge_tool = FunctionTool.from_defaults(
                fn=query_knowledge_base,
                name="query_knowledge_base",
                description="Query the knowledge base for relevant information about resource allocation, best practices, and system capabilities"
            )
            
            context_tool = FunctionTool.from_defaults(
                fn=get_historical_context,
                name="get_historical_context", 
                description="Retrieve historical context and patterns for a specific project"
            )
            
            pattern_tool = FunctionTool.from_defaults(
                fn=analyze_team_patterns,
                name="analyze_team_patterns",
                description="Analyze performance patterns and workload history for specific team members"
            )
            
            # Create ReAct agent
            self.react_agent = ReActAgent.from_tools(
                [knowledge_tool, context_tool, pattern_tool],
                llm=self.service_context.llm,
                verbose=True
            )
            
            logger.info("✅ RAG-enhanced agent tools configured")
            
        except Exception as e:
            logger.error(f"Failed to setup RAG agents: {e}")
            raise
    
    async def trigger_workload_analysis_with_rag(
        self,
        project_key: str,
        include_completed: bool = False,
        send_notifications: bool = True
    ) -> WorkloadAnalysisResponse:
        """
        Enhanced workload analysis using RAG for better context awareness
        """
        workflow_id = f"rag_analysis_{datetime.now().timestamp()}"
        start_time = datetime.now()
        
        try:
            logger.info(f"🔄 Starting RAG-enhanced workload analysis: {workflow_id}")
            
            # Step 1: Gather contextual information using RAG
            logger.info("Step 1: Gathering contextual information...")
            
            context_query = f"What are the best resource allocation strategies for project {project_key}? " \
                          f"Include historical patterns, team performance data, and relevant best practices."
            
            contextual_insights = await asyncio.get_event_loop().run_in_executor(
                None, self.react_agent.chat, context_query
            )
            
            logger.info(f"📚 Contextual insights gathered: {len(str(contextual_insights))} characters")
            
            # Step 2: Enhanced JIRA data analysis with context
            logger.info("Step 2: Enhanced JIRA data analysis...")
            
            jira_data = await self._send_agent_message(
                "jira_connector",
                "sync_project_data", 
                {"project_key": project_key}
            )
            
            # Enrich JIRA data with historical context
            enriched_context = {
                "project_key": project_key,
                "contextual_insights": str(contextual_insights),
                "historical_patterns": await self._get_historical_patterns(project_key),
                "jira_data": jira_data
            }
            
            # Step 3: RAG-enhanced AI analysis
            logger.info("Step 3: RAG-enhanced AI analysis...")
            
            analysis_result = await self._send_agent_message(
                "resource_allocation_agent",
                "trigger_workload_analysis",
                {
                    "project_key": project_key,
                    "include_completed": include_completed,
                    "force_refresh": True,
                    "enhanced_context": enriched_context
                }
            )
            
            # Step 4: Update knowledge base with new insights
            logger.info("Step 4: Updating knowledge base...")
            await self._update_knowledge_base(project_key, analysis_result, jira_data)
            
            # Step 5: Send enhanced notifications
            if send_notifications:
                logger.info("Step 5: Sending RAG-enhanced notifications...")
                await self._send_enhanced_notifications(project_key, analysis_result, str(contextual_insights))
            
            # Complete workflow
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            # Update RAG statistics
            self.rag_stats["agent_interactions"] += 1
            
            logger.info(f"✅ RAG-enhanced analysis completed: {workflow_id} ({processing_time}ms)")
            
            # Convert to response model
            response = WorkloadAnalysisResponse(**analysis_result)
            return response
            
        except Exception as e:
            logger.error(f"❌ RAG-enhanced analysis failed: {workflow_id} - {e}")
            raise
    
    async def _get_historical_patterns(self, project_key: str) -> Dict[str, Any]:
        """Get historical patterns for a project using RAG"""
        try:
            query = f"Historical workload patterns, success rates, and team performance for project {project_key}"
            
            response = await asyncio.get_event_loop().run_in_executor(
                None, self.query_engine.query, query
            )
            
            return {
                "patterns_found": True,
                "insights": str(response),
                "confidence": 0.7,
                "source": "rag_knowledge_base"
            }
            
        except Exception as e:
            logger.warning(f"Could not retrieve historical patterns: {e}")
            return {
                "patterns_found": False,
                "insights": "No historical patterns available",
                "confidence": 0.0,
                "source": "error"
            }
    
    async def _update_knowledge_base(self, project_key: str, analysis_result: Dict[str, Any], jira_data: Dict[str, Any]):
        """Update knowledge base with new analysis results"""
        try:
            # Create document from analysis results
            doc_text = f"""
            Project: {project_key}
            Analysis Date: {datetime.now().isoformat()}
            Total Issues: {analysis_result.get('total_issues', 0)}
            Suggestions Generated: {analysis_result.get('suggestions_count', 0)}
            Processing Time: {analysis_result.get('processing_time_ms', 0)}ms
            
            Workload Distribution: {analysis_result.get('workload_distribution', {})}
            Bottlenecks: {analysis_result.get('bottlenecks', [])}
            Recommendations: {analysis_result.get('recommendations', [])}
            
            Team Performance Insights:
            - Workload variance: {jira_data.get('workload_analysis', {}).get('workload_variance', 'N/A')}
            - Critical issues: {analysis_result.get('total_issues', 0)}
            - Success indicators: Analysis completed successfully with actionable suggestions
            """
            
            # Add to knowledge base
            doc = Document(
                text=doc_text,
                metadata={
                    "type": "analysis_result",
                    "project_key": project_key,
                    "timestamp": datetime.now().isoformat(),
                    "suggestions_count": analysis_result.get('suggestions_count', 0)
                }
            )
            
            self.vector_index.insert(doc)
            self.knowledge_documents.append(doc)
            self.rag_stats["documents_indexed"] += 1
            
            logger.info(f"📚 Knowledge base updated with analysis results for {project_key}")
            
        except Exception as e:
            logger.error(f"Failed to update knowledge base: {e}")
    
    async def _send_enhanced_notifications(
        self,
        project_key: str,
        analysis_result: Dict[str, Any],
        contextual_insights: str
    ):
        """Send notifications enhanced with RAG insights"""
        try:
            # Enhance notification data with contextual insights
            enhanced_data = {
                **analysis_result,
                "contextual_insights": contextual_insights,
                "knowledge_based_recommendations": True,
                "rag_enhanced": True
            }
            
            # Send to notification agent
            await self._send_agent_message(
                "notification_agent",
                "send_workload_analysis",
                {
                    "recipient_email": "manager@company.com",  # From config
                    "recipient_name": "Project Manager",
                    "template_data": enhanced_data
                }
            )
            
            self.system_stats["total_notifications"] += 1
            
        except Exception as e:
            logger.error(f"Failed to send enhanced notifications: {e}")
    
    async def query_intelligent_insights(self, query: str) -> Dict[str, Any]:
        """
        Query the system for intelligent insights using RAG
        Public API for advanced queries
        """
        try:
            start_time = datetime.now()
            
            # Use ReAct agent for complex reasoning
            response = await asyncio.get_event_loop().run_in_executor(
                None, self.react_agent.chat, query
            )
            
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            self.rag_stats["queries_processed"] += 1
            
            return {
                "query": query,
                "response": str(response),
                "processing_time_ms": processing_time,
                "source": "rag_agent",
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to process intelligent query: {e}")
            return {
                "query": query,
                "error": str(e),
                "source": "error",
                "timestamp": datetime.now().isoformat()
            }
    
    async def get_enhanced_system_status(self) -> Dict[str, Any]:
        """Get system status including RAG components"""
        base_status = await self.get_system_status()
        
        rag_status = {
            "llamaindex_initialized": self.vector_index is not None,
            "knowledge_base_documents": len(self.knowledge_documents),
            "vector_store_connected": self.vector_store is not None,
            "react_agent_ready": self.react_agent is not None,
            "rag_statistics": self.rag_stats
        }
        
        base_status["rag_enhancement"] = rag_status
        return base_status
    
    async def shutdown(self) -> bool:
        """Enhanced shutdown with LlamaIndex cleanup"""
        try:
            logger.info("🔄 Shutting down LlamaIndex-Enhanced Orchestrator...")
            
            # Cleanup LlamaIndex components
            if self.chroma_client:
                # Persist any remaining data
                logger.info("Persisting vector store data...")
            
            # Call parent shutdown
            return await super().shutdown()
            
        except Exception as e:
            logger.error(f"Error during enhanced shutdown: {e}")
            return False


# Factory function for creating enhanced orchestrator
async def create_llamaindex_enhanced_orchestrator() -> LlamaIndexEnhancedOrchestrator:
    """Create and initialize LlamaIndex-enhanced orchestrator"""
    orchestrator = LlamaIndexEnhancedOrchestrator()
    
    success = await orchestrator.initialize()
    if not success:
        raise RuntimeError("Failed to initialize LlamaIndex-enhanced orchestrator")
    
    return orchestrator