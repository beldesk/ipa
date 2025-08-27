"""
Real-time Metrics Collection Service
Collects actual system metrics instead of mock data
"""

import asyncio
import time
import psutil
import threading
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from collections import defaultdict, deque
from loguru import logger
import sqlalchemy as sa
from sqlalchemy.orm import sessionmaker

from src.infrastructure.config.settings import settings
from src.infrastructure.config.database import get_db


@dataclass
class SystemMetrics:
    """System performance metrics"""
    timestamp: str
    cpu_usage: float
    memory_usage: float
    disk_usage: float
    load_average: List[float]
    network_io: Dict[str, float]
    disk_io: Dict[str, float]


@dataclass
class ApplicationMetrics:
    """Application-specific metrics"""
    timestamp: str
    active_connections: int
    requests_per_minute: float
    average_response_time_ms: float
    error_rate_percent: float
    total_requests: int
    failed_requests: int


@dataclass
class AgentMetrics:
    """Agent performance metrics"""
    agent_id: str
    timestamp: str
    requests_processed: int
    avg_response_time_ms: float
    error_count: int
    last_activity: str
    status: str
    custom_metrics: Dict[str, Any]


@dataclass
class DatabaseMetrics:
    """Database performance metrics"""
    timestamp: str
    connection_pool_size: int
    active_connections: int
    query_count: int
    avg_query_time_ms: float
    slow_queries: int
    connection_errors: int


class MetricsCollector:
    """
    Real-time metrics collection service
    
    Collects and aggregates metrics from:
    - System performance (CPU, memory, disk, network)
    - Application performance (requests, responses, errors)
    - Agent performance (processing times, error rates)
    - Database performance (connections, queries)
    """
    
    def __init__(self):
        self.is_running = False
        self.collection_interval = 5  # seconds
        self.metrics_history_size = 1000  # Keep last 1000 data points
        
        # Metrics storage
        self.system_metrics: deque = deque(maxlen=self.metrics_history_size)
        self.app_metrics: deque = deque(maxlen=self.metrics_history_size)
        self.agent_metrics: Dict[str, deque] = defaultdict(lambda: deque(maxlen=self.metrics_history_size))
        self.db_metrics: deque = deque(maxlen=self.metrics_history_size)
        
        # Application state tracking
        self.app_start_time = time.time()
        self.request_counter = 0
        self.error_counter = 0
        self.response_times = deque(maxlen=100)  # Last 100 response times
        self.active_connections = 0
        
        # Agent state tracking
        self.agent_states: Dict[str, Dict[str, Any]] = {}
        
        # Database connection tracking
        self.db_query_times = deque(maxlen=100)
        self.db_query_counter = 0
        self.db_error_counter = 0
        
        # Background collection task
        self.collection_task: Optional[asyncio.Task] = None
        
        logger.info("Metrics collector initialized")
    
    async def start(self):
        """Start metrics collection"""
        if self.is_running:
            logger.warning("Metrics collector already running")
            return
        
        self.is_running = True
        self.collection_task = asyncio.create_task(self._collection_loop())
        logger.info("✅ Metrics collection started")
    
    async def stop(self):
        """Stop metrics collection"""
        self.is_running = False
        if self.collection_task:
            self.collection_task.cancel()
            try:
                await self.collection_task
            except asyncio.CancelledError:
                pass
        logger.info("✅ Metrics collection stopped")
    
    async def _collection_loop(self):
        """Main metrics collection loop"""
        while self.is_running:
            try:
                await self._collect_metrics()
                await asyncio.sleep(self.collection_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Metrics collection error: {e}")
                await asyncio.sleep(self.collection_interval)
    
    async def _collect_metrics(self):
        """Collect all metrics"""
        timestamp = datetime.now().isoformat()
        
        # Collect system metrics
        try:
            system_metrics = await self._collect_system_metrics(timestamp)
            self.system_metrics.append(system_metrics)
        except Exception as e:
            logger.error(f"Failed to collect system metrics: {e}")
        
        # Collect application metrics
        try:
            app_metrics = await self._collect_application_metrics(timestamp)
            self.app_metrics.append(app_metrics)
        except Exception as e:
            logger.error(f"Failed to collect application metrics: {e}")
        
        # Collect database metrics
        try:
            db_metrics = await self._collect_database_metrics(timestamp)
            self.db_metrics.append(db_metrics)
        except Exception as e:
            logger.error(f"Failed to collect database metrics: {e}")
    
    async def _collect_system_metrics(self, timestamp: str) -> SystemMetrics:
        """Collect system performance metrics"""
        # CPU metrics
        cpu_usage = psutil.cpu_percent(interval=0.1)
        
        # Memory metrics
        memory = psutil.virtual_memory()
        memory_usage = memory.percent
        
        # Disk metrics
        disk = psutil.disk_usage('/')
        disk_usage = disk.percent
        
        # Load average (Unix-like systems)
        try:
            load_average = list(psutil.getloadavg())
        except AttributeError:
            # Windows doesn't have load average
            load_average = [cpu_usage / 100, cpu_usage / 100, cpu_usage / 100]
        
        # Network I/O
        try:
            net_io = psutil.net_io_counters()
            network_io = {
                "bytes_sent": net_io.bytes_sent,
                "bytes_recv": net_io.bytes_recv,
                "packets_sent": net_io.packets_sent,
                "packets_recv": net_io.packets_recv
            }
        except Exception:
            network_io = {"bytes_sent": 0, "bytes_recv": 0, "packets_sent": 0, "packets_recv": 0}
        
        # Disk I/O
        try:
            disk_io_counters = psutil.disk_io_counters()
            disk_io = {
                "read_bytes": disk_io_counters.read_bytes,
                "write_bytes": disk_io_counters.write_bytes,
                "read_count": disk_io_counters.read_count,
                "write_count": disk_io_counters.write_count
            }
        except Exception:
            disk_io = {"read_bytes": 0, "write_bytes": 0, "read_count": 0, "write_count": 0}
        
        return SystemMetrics(
            timestamp=timestamp,
            cpu_usage=cpu_usage,
            memory_usage=memory_usage,
            disk_usage=disk_usage,
            load_average=load_average,
            network_io=network_io,
            disk_io=disk_io
        )
    
    async def _collect_application_metrics(self, timestamp: str) -> ApplicationMetrics:
        """Collect application performance metrics"""
        # Calculate requests per minute
        uptime_minutes = max((time.time() - self.app_start_time) / 60, 1)
        requests_per_minute = self.request_counter / uptime_minutes
        
        # Calculate average response time
        avg_response_time = sum(self.response_times) / len(self.response_times) if self.response_times else 0
        
        # Calculate error rate
        total_requests = max(self.request_counter, 1)
        error_rate = (self.error_counter / total_requests) * 100
        
        return ApplicationMetrics(
            timestamp=timestamp,
            active_connections=self.active_connections,
            requests_per_minute=requests_per_minute,
            average_response_time_ms=avg_response_time,
            error_rate_percent=error_rate,
            total_requests=self.request_counter,
            failed_requests=self.error_counter
        )
    
    async def _collect_database_metrics(self, timestamp: str) -> DatabaseMetrics:
        """Collect database performance metrics"""
        try:
            # Get database engine info
            from src.infrastructure.config.database import engine
            
            # Connection pool metrics
            pool = engine.pool
            connection_pool_size = pool.size()
            active_connections = pool.checkedin() + pool.checkedout()
            
            # Query metrics
            avg_query_time = sum(self.db_query_times) / len(self.db_query_times) if self.db_query_times else 0
            
            # Slow queries (>1000ms)
            slow_queries = len([t for t in self.db_query_times if t > 1000])
            
            return DatabaseMetrics(
                timestamp=timestamp,
                connection_pool_size=connection_pool_size,
                active_connections=active_connections,
                query_count=self.db_query_counter,
                avg_query_time_ms=avg_query_time,
                slow_queries=slow_queries,
                connection_errors=self.db_error_counter
            )
        except Exception as e:
            logger.error(f"Failed to collect database metrics: {e}")
            return DatabaseMetrics(
                timestamp=timestamp,
                connection_pool_size=0,
                active_connections=0,
                query_count=self.db_query_counter,
                avg_query_time_ms=0,
                slow_queries=0,
                connection_errors=self.db_error_counter
            )
    
    # Tracking methods for application metrics
    def track_request(self, response_time_ms: float, is_error: bool = False):
        """Track a request"""
        self.request_counter += 1
        self.response_times.append(response_time_ms)
        
        if is_error:
            self.error_counter += 1
    
    def track_connection(self, delta: int):
        """Track connection changes"""
        self.active_connections = max(0, self.active_connections + delta)
    
    def track_agent_activity(self, agent_id: str, response_time_ms: float, is_error: bool = False, custom_metrics: Dict[str, Any] = None):
        """Track agent activity"""
        if agent_id not in self.agent_states:
            self.agent_states[agent_id] = {
                "requests_processed": 0,
                "total_response_time": 0,
                "error_count": 0,
                "last_activity": datetime.now().isoformat(),
                "status": "active",
                "custom_metrics": {}
            }
        
        state = self.agent_states[agent_id]
        state["requests_processed"] += 1
        state["total_response_time"] += response_time_ms
        state["last_activity"] = datetime.now().isoformat()
        
        if is_error:
            state["error_count"] += 1
        
        if custom_metrics:
            state["custom_metrics"].update(custom_metrics)
        
        # Create agent metrics snapshot
        agent_metrics = AgentMetrics(
            agent_id=agent_id,
            timestamp=datetime.now().isoformat(),
            requests_processed=state["requests_processed"],
            avg_response_time_ms=state["total_response_time"] / state["requests_processed"],
            error_count=state["error_count"],
            last_activity=state["last_activity"],
            status=state["status"],
            custom_metrics=state["custom_metrics"]
        )
        
        self.agent_metrics[agent_id].append(agent_metrics)
    
    def track_database_query(self, query_time_ms: float, is_error: bool = False):
        """Track database query"""
        self.db_query_counter += 1
        self.db_query_times.append(query_time_ms)
        
        if is_error:
            self.db_error_counter += 1
    
    # Retrieval methods
    def get_current_system_metrics(self) -> Optional[Dict[str, Any]]:
        """Get latest system metrics"""
        if not self.system_metrics:
            return None
        
        latest = self.system_metrics[-1]
        return asdict(latest)
    
    def get_current_application_metrics(self) -> Optional[Dict[str, Any]]:
        """Get latest application metrics"""
        if not self.app_metrics:
            return None
        
        latest = self.app_metrics[-1]
        return asdict(latest)
    
    def get_current_database_metrics(self) -> Optional[Dict[str, Any]]:
        """Get latest database metrics"""
        if not self.db_metrics:
            return None
        
        latest = self.db_metrics[-1]
        return asdict(latest)
    
    def get_agent_metrics(self, agent_id: Optional[str] = None) -> Dict[str, Any]:
        """Get agent metrics"""
        if agent_id:
            if agent_id in self.agent_metrics and self.agent_metrics[agent_id]:
                latest = self.agent_metrics[agent_id][-1]
                return asdict(latest)
            return {}
        
        # Return all agents
        result = {}
        for aid, metrics_list in self.agent_metrics.items():
            if metrics_list:
                result[aid] = asdict(metrics_list[-1])
        
        return result
    
    def get_performance_history(self, period_hours: int = 1) -> List[Dict[str, Any]]:
        """Get performance metrics history"""
        cutoff_time = datetime.now() - timedelta(hours=period_hours)
        
        history = []
        for sys_metric, app_metric in zip(self.system_metrics, self.app_metrics):
            metric_time = datetime.fromisoformat(sys_metric.timestamp)
            if metric_time >= cutoff_time:
                combined = {
                    "timestamp": sys_metric.timestamp,
                    "cpu_usage": sys_metric.cpu_usage,
                    "memory_usage": sys_metric.memory_usage,
                    "disk_usage": sys_metric.disk_usage,
                    "response_time_ms": app_metric.average_response_time_ms,
                    "requests_per_minute": app_metric.requests_per_minute,
                    "error_rate": app_metric.error_rate_percent
                }
                history.append(combined)
        
        return history
    
    def get_uptime_seconds(self) -> float:
        """Get application uptime in seconds"""
        return time.time() - self.app_start_time
    
    def get_comprehensive_stats(self) -> Dict[str, Any]:
        """Get comprehensive system statistics"""
        uptime_hours = self.get_uptime_seconds() / 3600
        
        # Agent statistics
        agent_stats = {}
        for agent_id, state in self.agent_states.items():
            agent_stats[agent_id] = {
                "total_requests": state["requests_processed"],
                "avg_response_time_ms": state["total_response_time"] / max(state["requests_processed"], 1),
                "error_count": state["error_count"],
                "error_rate_percent": (state["error_count"] / max(state["requests_processed"], 1)) * 100,
                "status": state["status"],
                "last_activity": state["last_activity"]
            }
        
        return {
            "overview": {
                "system_uptime_hours": uptime_hours,
                "total_requests_processed": self.request_counter,
                "total_errors": self.error_counter,
                "overall_error_rate_percent": (self.error_counter / max(self.request_counter, 1)) * 100,
                "avg_response_time_ms": sum(self.response_times) / len(self.response_times) if self.response_times else 0
            },
            "agents": agent_stats,
            "database": {
                "total_queries": self.db_query_counter,
                "query_errors": self.db_error_counter,
                "avg_query_time_ms": sum(self.db_query_times) / len(self.db_query_times) if self.db_query_times else 0,
                "slow_queries": len([t for t in self.db_query_times if t > 1000])
            }
        }


# Global metrics collector instance
metrics_collector = MetricsCollector()


# Context managers and decorators for automatic metrics tracking
class RequestTracker:
    """Context manager for tracking requests"""
    
    def __init__(self):
        self.start_time = None
    
    def __enter__(self):
        self.start_time = time.time()
        metrics_collector.track_connection(1)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.start_time:
            response_time = (time.time() - self.start_time) * 1000  # Convert to ms
            is_error = exc_type is not None
            metrics_collector.track_request(response_time, is_error)
        
        metrics_collector.track_connection(-1)


class AgentTracker:
    """Context manager for tracking agent operations"""
    
    def __init__(self, agent_id: str, custom_metrics: Dict[str, Any] = None):
        self.agent_id = agent_id
        self.custom_metrics = custom_metrics or {}
        self.start_time = None
    
    def __enter__(self):
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.start_time:
            response_time = (time.time() - self.start_time) * 1000  # Convert to ms
            is_error = exc_type is not None
            metrics_collector.track_agent_activity(
                self.agent_id, 
                response_time, 
                is_error, 
                self.custom_metrics
            )


class DatabaseTracker:
    """Context manager for tracking database operations"""
    
    def __init__(self):
        self.start_time = None
    
    def __enter__(self):
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.start_time:
            query_time = (time.time() - self.start_time) * 1000  # Convert to ms
            is_error = exc_type is not None
            metrics_collector.track_database_query(query_time, is_error)


# Initialization function
async def initialize_metrics_collector():
    """Initialize and start the metrics collector"""
    await metrics_collector.start()
    logger.info("✅ Metrics collector initialized and started")


async def shutdown_metrics_collector():
    """Shutdown the metrics collector"""
    await metrics_collector.stop()
    logger.info("✅ Metrics collector shutdown complete")