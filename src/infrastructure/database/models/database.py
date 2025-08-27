"""
Database models for JIRA Resource Allocation System
SQLAlchemy models for audit logging and system data
"""

from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, Float, JSON, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
from enum import Enum
import uuid

from src.infrastructure.config.database import Base


class TaskStatus(str, Enum):
    """JIRA task status enumeration"""
    OPEN = "Open"
    IN_PROGRESS = "In Progress"
    DONE = "Done"
    BLOCKED = "Blocked"
    REVIEW = "Code Review"


class TaskPriority(str, Enum):
    """JIRA task priority enumeration"""
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class AllocationStatus(str, Enum):
    """Resource allocation status"""
    SUGGESTED = "Suggested"
    ACCEPTED = "Accepted"
    REJECTED = "Rejected"
    IMPLEMENTED = "Implemented"


class NotificationStatus(str, Enum):
    """Notification delivery status"""
    PENDING = "Pending"
    SENT = "Sent"
    FAILED = "Failed"
    DELIVERED = "Delivered"


class JIRATask(Base):
    """JIRA task/issue model"""
    __tablename__ = "jira_tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    jira_id = Column(String(50), unique=True, nullable=False, index=True)
    key = Column(String(50), nullable=False, index=True)
    summary = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Task metadata
    status = Column(String(50), nullable=False)
    priority = Column(String(50), nullable=False)
    assignee = Column(String(100))
    reporter = Column(String(100))
    
    # Workload and timing
    story_points = Column(Float)
    estimated_hours = Column(Float)
    remaining_hours = Column(Float)
    due_date = Column(DateTime)
    
    # Skills and requirements
    required_skills = Column(JSON)  # List of required skills
    complexity = Column(Integer, default=1)  # 1-5 scale
    
    # Metadata
    project_key = Column(String(20), nullable=False)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    last_synced = Column(DateTime, default=func.now())
    
    # Relationships
    allocations = relationship("ResourceAllocation", back_populates="task")


class Developer(Base):
    """Developer/resource model"""
    __tablename__ = "developers"
    
    id = Column(Integer, primary_key=True, index=True)
    jira_username = Column(String(100), unique=True, nullable=False)
    email = Column(String(255), nullable=False)
    display_name = Column(String(255), nullable=False)
    
    # Capacity and skills
    max_story_points = Column(Float, default=20.0)  # Per sprint
    max_hours_per_day = Column(Float, default=8.0)
    skills = Column(JSON)  # List of skills with proficiency levels
    
    # Current workload
    current_story_points = Column(Float, default=0.0)
    current_tasks_count = Column(Integer, default=0)
    
    # Metadata
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    allocations = relationship("ResourceAllocation", back_populates="developer")


class ResourceAllocation(Base):
    """AI-generated resource allocation suggestions"""
    __tablename__ = "resource_allocations"
    
    id = Column(Integer, primary_key=True, index=True)
    allocation_id = Column(String(36), unique=True, default=lambda: str(uuid.uuid4()))
    
    # References
    task_id = Column(Integer, ForeignKey("jira_tasks.id"), nullable=False)
    current_assignee_id = Column(Integer, ForeignKey("developers.id"))
    suggested_assignee_id = Column(Integer, ForeignKey("developers.id"))
    
    # Allocation details
    allocation_type = Column(String(50), nullable=False)  # "reassign", "priority_change", "split"
    confidence_score = Column(Float, nullable=False)  # 0.0-1.0
    reasoning = Column(Text, nullable=False)
    
    # Status and timing
    status = Column(String(50), default=AllocationStatus.SUGGESTED)
    suggested_at = Column(DateTime, default=func.now())
    reviewed_at = Column(DateTime)
    implemented_at = Column(DateTime)
    
    # Manager feedback
    manager_feedback = Column(Text)
    acceptance_reason = Column(Text)
    
    # AI model info
    model_version = Column(String(100))
    processing_time_ms = Column(Integer)
    
    # Relationships
    task = relationship("JIRATask", back_populates="allocations")
    current_assignee = relationship("Developer", foreign_keys=[current_assignee_id], back_populates="allocations")
    suggested_assignee = relationship("Developer", foreign_keys=[suggested_assignee_id])


class NotificationLog(Base):
    """Email notification audit log"""
    __tablename__ = "notification_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    notification_id = Column(String(36), unique=True, default=lambda: str(uuid.uuid4()))
    
    # Notification details
    recipient_email = Column(String(255), nullable=False)
    recipient_name = Column(String(255))
    subject = Column(String(500), nullable=False)
    
    # Content and context
    allocation_id = Column(String(36), ForeignKey("resource_allocations.allocation_id"))
    template_name = Column(String(100))
    message_body = Column(Text)
    
    # Delivery status
    status = Column(String(50), default=NotificationStatus.PENDING)
    sent_at = Column(DateTime)
    delivered_at = Column(DateTime)
    error_message = Column(Text)
    retry_count = Column(Integer, default=0)
    
    # Email provider details
    provider = Column(String(50))  # "smtp", "sendgrid", etc.
    message_id = Column(String(255))  # Provider message ID
    
    # Metadata
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class AuditLog(Base):
    """System audit log for all AI decisions and actions"""
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    log_id = Column(String(36), unique=True, default=lambda: str(uuid.uuid4()))
    
    # Event details
    event_type = Column(String(100), nullable=False)  # "analysis_triggered", "allocation_suggested", etc.
    component = Column(String(100), nullable=False)  # "ResourceAllocationAgent", "JIRAConnector", etc.
    
    # Context
    user_id = Column(String(100))
    session_id = Column(String(100))
    request_id = Column(String(100))
    
    # Event data
    event_data = Column(JSON)  # Flexible JSON for event-specific data
    metadata = Column(JSON)    # Additional metadata
    
    # Timing and performance
    timestamp = Column(DateTime, default=func.now())
    processing_time_ms = Column(Integer)
    
    # Classification
    severity = Column(String(20), default="INFO")  # DEBUG, INFO, WARNING, ERROR, CRITICAL
    success = Column(Boolean, default=True)
    error_message = Column(Text)


class SystemMetrics(Base):
    """System performance and usage metrics"""
    __tablename__ = "system_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Time-based metrics
    timestamp = Column(DateTime, default=func.now())
    metric_name = Column(String(100), nullable=False)
    metric_value = Column(Float, nullable=False)
    metric_unit = Column(String(50))
    
    # Categorization
    category = Column(String(50))  # "performance", "usage", "ai_model", etc.
    component = Column(String(100))
    
    # Additional context
    tags = Column(JSON)  # Key-value pairs for filtering and grouping