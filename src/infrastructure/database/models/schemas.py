"""
Pydantic schemas for API request/response models
"""

from pydantic import BaseModel, EmailStr, Field, validator
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class TaskStatusSchema(str, Enum):
    """Task status enumeration"""
    OPEN = "Open"
    IN_PROGRESS = "In Progress"
    DONE = "Done"
    BLOCKED = "Blocked"
    REVIEW = "Code Review"


class TaskPrioritySchema(str, Enum):
    """Task priority enumeration"""
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class AllocationStatusSchema(str, Enum):
    """Allocation status enumeration"""
    SUGGESTED = "Suggested"
    ACCEPTED = "Accepted"
    REJECTED = "Rejected"
    IMPLEMENTED = "Implemented"


# JIRA Task Schemas
class JIRATaskBase(BaseModel):
    """Base JIRA task model"""
    jira_id: str
    key: str
    summary: str
    description: Optional[str] = None
    status: str
    priority: str
    assignee: Optional[str] = None
    reporter: Optional[str] = None
    story_points: Optional[float] = None
    estimated_hours: Optional[float] = None
    remaining_hours: Optional[float] = None
    due_date: Optional[datetime] = None
    required_skills: Optional[List[str]] = []
    complexity: int = Field(default=1, ge=1, le=5)
    project_key: str


class JIRATaskCreate(JIRATaskBase):
    """Schema for creating JIRA task"""
    pass


class JIRATaskUpdate(BaseModel):
    """Schema for updating JIRA task"""
    summary: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    assignee: Optional[str] = None
    story_points: Optional[float] = None
    estimated_hours: Optional[float] = None
    remaining_hours: Optional[float] = None
    due_date: Optional[datetime] = None
    required_skills: Optional[List[str]] = None
    complexity: Optional[int] = Field(None, ge=1, le=5)


class JIRATaskResponse(JIRATaskBase):
    """Schema for JIRA task response"""
    id: int
    created_at: datetime
    updated_at: datetime
    last_synced: datetime
    
    class Config:
        orm_mode = True


# Developer Schemas
class DeveloperBase(BaseModel):
    """Base developer model"""
    jira_username: str
    email: EmailStr
    display_name: str
    max_story_points: float = 20.0
    max_hours_per_day: float = 8.0
    skills: Optional[Dict[str, int]] = {}  # skill: proficiency_level (1-5)
    is_active: bool = True


class DeveloperCreate(DeveloperBase):
    """Schema for creating developer"""
    pass


class DeveloperUpdate(BaseModel):
    """Schema for updating developer"""
    email: Optional[EmailStr] = None
    display_name: Optional[str] = None
    max_story_points: Optional[float] = None
    max_hours_per_day: Optional[float] = None
    skills: Optional[Dict[str, int]] = None
    is_active: Optional[bool] = None


class DeveloperResponse(DeveloperBase):
    """Schema for developer response"""
    id: int
    current_story_points: float
    current_tasks_count: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        orm_mode = True


# Resource Allocation Schemas
class ResourceAllocationBase(BaseModel):
    """Base resource allocation model"""
    allocation_type: str
    confidence_score: float = Field(ge=0.0, le=1.0)
    reasoning: str
    model_version: Optional[str] = None


class AllocationSuggestion(ResourceAllocationBase):
    """AI-generated allocation suggestion"""
    task_key: str
    current_assignee: Optional[str] = None
    suggested_assignee: Optional[str] = None
    priority_change: Optional[str] = None
    estimated_impact: Optional[str] = None


class ResourceAllocationCreate(ResourceAllocationBase):
    """Schema for creating resource allocation"""
    task_id: int
    current_assignee_id: Optional[int] = None
    suggested_assignee_id: Optional[int] = None


class ResourceAllocationUpdate(BaseModel):
    """Schema for updating resource allocation"""
    status: Optional[AllocationStatusSchema] = None
    manager_feedback: Optional[str] = None
    acceptance_reason: Optional[str] = None


class ResourceAllocationResponse(ResourceAllocationBase):
    """Schema for resource allocation response"""
    id: int
    allocation_id: str
    task_id: int
    current_assignee_id: Optional[int] = None
    suggested_assignee_id: Optional[int] = None
    status: str
    suggested_at: datetime
    reviewed_at: Optional[datetime] = None
    implemented_at: Optional[datetime] = None
    manager_feedback: Optional[str] = None
    processing_time_ms: Optional[int] = None
    
    class Config:
        orm_mode = True


# Analysis and AI Schemas
class WorkloadAnalysisRequest(BaseModel):
    """Request for workload analysis"""
    project_key: Optional[str] = None
    include_completed: bool = False
    max_tasks: int = Field(default=500, le=500)  # PRD requirement
    force_refresh: bool = False


class WorkloadAnalysisResponse(BaseModel):
    """Response for workload analysis"""
    analysis_id: str
    total_tasks: int
    active_tasks: int
    suggestions_count: int
    processing_time_ms: int
    suggestions: List[AllocationSuggestion]
    workload_distribution: Dict[str, float]
    bottlenecks: List[str]
    recommendations: List[str]


# Notification Schemas
class NotificationBase(BaseModel):
    """Base notification model"""
    recipient_email: EmailStr
    recipient_name: Optional[str] = None
    subject: str
    template_name: Optional[str] = None


class NotificationCreate(NotificationBase):
    """Schema for creating notification"""
    allocation_id: str
    message_body: str


class NotificationResponse(NotificationBase):
    """Schema for notification response"""
    id: int
    notification_id: str
    allocation_id: Optional[str] = None
    status: str
    sent_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    error_message: Optional[str] = None
    retry_count: int
    provider: Optional[str] = None
    created_at: datetime
    
    class Config:
        orm_mode = True


# System Monitoring Schemas
class HealthCheckResponse(BaseModel):
    """Health check response"""
    status: str
    timestamp: datetime
    version: str
    components: Dict[str, str]
    uptime_seconds: float


class SystemMetricsResponse(BaseModel):
    """System metrics response"""
    cpu_usage: float
    memory_usage: float
    active_connections: int
    total_analyses: int
    successful_notifications: int
    failed_notifications: int
    ai_model_status: str
    database_status: str


# AI Model Schemas
class AIModelStatus(BaseModel):
    """AI model status information"""
    model_name: str
    model_loaded: bool
    device: str
    memory_usage_mb: float
    last_inference_time_ms: Optional[int] = None
    total_inferences: int
    error_rate: float


# Error Schemas
class ErrorResponse(BaseModel):
    """Standard error response"""
    error: str
    detail: Optional[str] = None
    timestamp: datetime
    request_id: Optional[str] = None