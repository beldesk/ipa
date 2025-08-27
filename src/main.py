"""
JIRA Resource Allocation & Notification System - Main Application
FastAPI-based orchestrator for AI agents
"""

from fastapi import FastAPI, BackgroundTasks, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import uvicorn
from loguru import logger
import traceback
from datetime import datetime

from src.infrastructure.config.settings import settings
from src.infrastructure.config.database import init_database, test_database_connection
from src.core.orchestration.orchestrator import create_system_orchestrator
from src.core.ai.llamaindex_orchestrator import create_llamaindex_enhanced_orchestrator
from src.infrastructure.monitoring.metrics_collector import initialize_metrics_collector, shutdown_metrics_collector
from src.interfaces.api.endpoints import health, agents, monitoring
from src.shared.utils.logger import setup_logging
from src.infrastructure.database.models.schemas import WorkloadAnalysisRequest, ErrorResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("🚀 Starting JIRA Resource Allocation System...")
    
    try:
        # Test database connection
        db_connected = await test_database_connection()
        if not db_connected:
            logger.error("Database connection failed!")
            raise RuntimeError("Database connection failed")
        
        # Initialize database
        await init_database()
        
        # Initialize metrics collector
        logger.info("📊 Initializing metrics collector...")
        await initialize_metrics_collector()
        
        # Initialize orchestrator (with optional LlamaIndex enhancement)
        use_llamaindex = getattr(settings.system, 'use_llamaindex', False)
        
        if use_llamaindex:
            logger.info("🦙 Using LlamaIndex-Enhanced Orchestrator")
            orchestrator = await create_llamaindex_enhanced_orchestrator()
        else:
            logger.info("🔧 Using Standard Orchestrator")
            orchestrator = await create_system_orchestrator()
            
        app.state.orchestrator = orchestrator
        
        logger.info("✅ System initialization complete")
        
        yield
        
    except Exception as e:
        logger.error(f"❌ System initialization failed: {e}")
        logger.error(traceback.format_exc())
        raise
    
    # Shutdown
    logger.info("🔄 Shutting down system...")
    try:
        if hasattr(app.state, 'orchestrator'):
            await app.state.orchestrator.shutdown()
        
        # Shutdown metrics collector
        logger.info("📊 Shutting down metrics collector...")
        await shutdown_metrics_collector()
        
        logger.info("✅ System shutdown complete")
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")


def create_app() -> FastAPI:
    """Create and configure FastAPI application"""
    
    # Setup logging first
    setup_logging()
    
    # Create FastAPI app
    app = FastAPI(
        title="JIRA Resource Allocation & Notification System",
        description="""
        Agentic AI system for intelligent JIRA resource allocation with notifications.
        
        ## Features
        
        * **AI-Powered Analysis**: Uses Mistral 7B for intelligent workload analysis
        * **JIRA Integration**: Seamless integration with JIRA projects
        * **Smart Notifications**: Automated email notifications for managers
        * **Resource Optimization**: Identifies bottlenecks and suggests optimizations
        * **Real-time Monitoring**: Comprehensive system monitoring and metrics
        
        ## Agents
        
        * **JIRA Connector Agent**: Fetches and updates JIRA data
        * **Resource Allocation Agent**: AI-powered decision making using Mistral 7B
        * **Notification Agent**: Email notifications and communication
        
        ## Workflows
        
        1. **Workload Analysis**: Fetch JIRA data → AI analysis → Generate suggestions → Send notifications
        2. **Manager Feedback**: Process feedback → Update suggestions → Implement changes
        3. **Periodic Monitoring**: Scheduled analysis and proactive notifications
        """,
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc"
    )
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Configure appropriately for production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Add custom middleware for request logging and metrics
    @app.middleware("http")
    async def log_requests_and_track_metrics(request: Request, call_next):
        from src.infrastructure.monitoring.metrics_collector import RequestTracker
        
        start_time = datetime.now()
        
        # Log request
        logger.info(f"🌐 {request.method} {request.url.path} - {request.client.host}")
        
        # Track request with metrics collector
        with RequestTracker():
            try:
                response = await call_next(request)
                
                # Calculate processing time
                process_time = (datetime.now() - start_time).total_seconds() * 1000
                
                # Log response
                logger.info(f"✅ {request.method} {request.url.path} - {response.status_code} ({process_time:.1f}ms)")
                
                # Add processing time header
                response.headers["X-Process-Time"] = f"{process_time:.1f}ms"
                
                return response
                
            except Exception as e:
                process_time = (datetime.now() - start_time).total_seconds() * 1000
                logger.error(f"❌ {request.method} {request.url.path} - Error ({process_time:.1f}ms): {e}")
                raise
    
    # Global exception handler
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger.error(f"Unhandled exception: {exc}")
        logger.error(traceback.format_exc())
        
        return JSONResponse(
            status_code=500,
            content=ErrorResponse(
                error="Internal server error",
                detail=str(exc) if settings.system.debug else "An unexpected error occurred",
                timestamp=datetime.now()
            ).dict()
        )
    
    # Include routers
    app.include_router(health.router, prefix="/api/v1", tags=["Health"])
    app.include_router(agents.router, prefix="/api/v1", tags=["Agents"])
    app.include_router(monitoring.router, prefix="/api/v1", tags=["Monitoring"])
    
    return app


# Create app instance
app = create_app()


@app.get("/")
async def root():
    """Root endpoint with system information"""
    return {
        "message": "JIRA Resource Allocation & Notification System",
        "version": "1.0.0",
        "description": "AI-powered resource allocation using Mistral 7B",
        "status": "running",
        "docs": "/docs",
        "health": "/api/v1/health",
        "agents": "/api/v1/agents/status",
        "monitoring": "/api/v1/metrics",
        "features": [
            "AI-powered workload analysis",
            "JIRA integration",
            "Smart notifications",
            "Resource optimization",
            "Real-time monitoring"
        ],
        "timestamp": datetime.now().isoformat()
    }


@app.post("/api/v1/analyze")
async def trigger_analysis(
    request: WorkloadAnalysisRequest,
    background_tasks: BackgroundTasks
):
    """
    Trigger standard workload analysis workflow
    
    This is the main endpoint for triggering the complete analysis workflow:
    1. Fetch data from JIRA
    2. Analyze with AI (Mistral 7B)
    3. Generate allocation suggestions
    4. Send notifications to managers
    """
    try:
        # Get orchestrator from app state
        if not hasattr(app.state, 'orchestrator'):
            raise HTTPException(
                status_code=503,
                detail="System not ready - orchestrator not initialized"
            )
        
        orchestrator = app.state.orchestrator
        
        # Trigger analysis workflow
        result = await orchestrator.trigger_workload_analysis(
            project_key=request.project_key or settings.jira.project_key or "DEFAULT",
            include_completed=request.include_completed,
            send_notifications=True
        )
        
        logger.info(f"Analysis triggered successfully - {result.suggestions_count} suggestions generated")
        
        return result
        
    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@app.post("/api/v1/analyze/enhanced")
async def trigger_enhanced_analysis(
    request: WorkloadAnalysisRequest,
    background_tasks: BackgroundTasks
):
    """
    Trigger RAG-enhanced workload analysis workflow
    
    This endpoint uses LlamaIndex for context-aware analysis:
    1. Gather contextual insights from knowledge base
    2. Fetch and enrich JIRA data with historical context
    3. Perform AI analysis with enhanced context
    4. Update knowledge base with new insights
    5. Send enhanced notifications
    """
    try:
        # Get orchestrator from app state
        if not hasattr(app.state, 'orchestrator'):
            raise HTTPException(
                status_code=503,
                detail="System not ready - orchestrator not initialized"
            )
        
        orchestrator = app.state.orchestrator
        
        # Check if using LlamaIndex-enhanced orchestrator
        if hasattr(orchestrator, 'trigger_workload_analysis_with_rag'):
            # Use RAG-enhanced analysis
            result = await orchestrator.trigger_workload_analysis_with_rag(
                project_key=request.project_key or settings.jira.project_key or "DEFAULT",
                include_completed=request.include_completed,
                send_notifications=True
            )
            
            logger.info(f"RAG-enhanced analysis completed - {result.suggestions_count} suggestions generated")
        else:
            # Fallback to standard analysis
            logger.warning("LlamaIndex orchestrator not available, falling back to standard analysis")
            result = await orchestrator.trigger_workload_analysis(
                project_key=request.project_key or settings.jira.project_key or "DEFAULT",
                include_completed=request.include_completed,
                send_notifications=True
            )
        
        return result
        
    except Exception as e:
        logger.error(f"Enhanced analysis failed: {e}")
        raise HTTPException(status_code=500, detail=f"Enhanced analysis failed: {str(e)}")


@app.post("/api/v1/query/insights")
async def query_insights(query_data: Dict[str, Any]):
    """
    Query the system for intelligent insights using RAG
    
    Allows natural language queries about:
    - Historical project patterns
    - Resource allocation best practices
    - Team performance insights
    - Prediction and recommendations
    """
    try:
        query = query_data.get("query")
        if not query:
            raise HTTPException(status_code=400, detail="Query text is required")
        
        # Get orchestrator
        if not hasattr(app.state, 'orchestrator'):
            raise HTTPException(status_code=503, detail="System not ready")
        
        orchestrator = app.state.orchestrator
        
        # Check if RAG capabilities are available
        if hasattr(orchestrator, 'query_intelligent_insights'):
            result = await orchestrator.query_intelligent_insights(query)
            return result
        else:
            raise HTTPException(
                status_code=501,
                detail="RAG capabilities not available. Please use LlamaIndex-enhanced orchestrator."
            )
        
    except Exception as e:
        logger.error(f"Insights query failed: {e}")
        raise HTTPException(status_code=500, detail=f"Query failed: {str(e)}")


@app.post("/api/v1/feedback/{allocation_id}/{action}")
async def submit_feedback(
    allocation_id: str,
    action: str,
    background_tasks: BackgroundTasks,
    comments: str = ""
):
    """
    Submit manager feedback on allocation suggestions
    
    Actions:
    - accept: Accept the suggestion and implement it
    - reject: Reject the suggestion
    """
    try:
        if action not in ["accept", "reject"]:
            raise HTTPException(
                status_code=400,
                detail="Invalid action. Must be 'accept' or 'reject'"
            )
        
        # Get orchestrator
        if not hasattr(app.state, 'orchestrator'):
            raise HTTPException(
                status_code=503,
                detail="System not ready"
            )
        
        orchestrator = app.state.orchestrator
        
        # Process feedback
        result = await orchestrator.process_manager_feedback(
            allocation_id=allocation_id,
            feedback=action,
            comments=comments
        )
        
        return {
            "message": f"Feedback processed: {action}",
            "allocation_id": allocation_id,
            "action": action,
            "comments": comments,
            "result": result,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Feedback processing failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to process feedback: {str(e)}")


@app.get("/api/v1/system/status")
async def get_system_status():
    """Get comprehensive system status"""
    try:
        if not hasattr(app.state, 'orchestrator'):
            return {
                "system_ready": False,
                "error": "Orchestrator not initialized"
            }
        
        orchestrator = app.state.orchestrator
        status = await orchestrator.get_system_status()
        
        return {
            "system_ready": True,
            "timestamp": datetime.now().isoformat(),
            **status
        }
        
    except Exception as e:
        logger.error(f"Failed to get system status: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get system status: {str(e)}")


@app.get("/api/v1/projects/{project_key}/analyze")
async def analyze_project(project_key: str, background_tasks: BackgroundTasks):
    """Analyze specific project workload"""
    try:
        request = WorkloadAnalysisRequest(
            project_key=project_key,
            include_completed=False,
            max_tasks=500,
            force_refresh=True
        )
        
        return await trigger_analysis(request, background_tasks)
        
    except Exception as e:
        logger.error(f"Project analysis failed: {e}")
        raise HTTPException(status_code=500, detail=f"Project analysis failed: {str(e)}")


if __name__ == "__main__":
    # Run the application
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.system.debug,
        log_level=settings.system.log_level.lower(),
        access_log=True
    )