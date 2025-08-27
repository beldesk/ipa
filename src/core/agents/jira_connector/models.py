"""
JIRA data models for structured task and project information
"""

from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class JIRAIssueType(str, Enum):
    """JIRA issue types"""
    STORY = "Story"
    TASK = "Task"
    BUG = "Bug"
    EPIC = "Epic"
    SUBTASK = "Sub-task"


class JIRAIssueStatus(str, Enum):
    """JIRA issue status"""
    OPEN = "Open"
    IN_PROGRESS = "In Progress"
    DONE = "Done"
    BLOCKED = "Blocked"
    REVIEW = "In Review"
    TESTING = "Testing"
    CLOSED = "Closed"


class JIRAIssuePriority(str, Enum):
    """JIRA issue priority"""
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium" 
    LOW = "Low"
    TRIVIAL = "Trivial"


class JIRAUser(BaseModel):
    """JIRA user model"""
    account_id: str
    email: Optional[str] = None
    display_name: str
    active: bool = True
    time_zone: Optional[str] = None


class JIRAProject(BaseModel):
    """JIRA project model"""
    id: str
    key: str
    name: str
    description: Optional[str] = None
    lead: Optional[JIRAUser] = None
    project_type: str
    url: Optional[str] = None


class JIRAIssue(BaseModel):
    """JIRA issue model with all relevant fields"""
    id: str
    key: str
    summary: str
    description: Optional[str] = None
    
    # Classification
    issue_type: str
    status: str
    priority: str
    
    # People
    assignee: Optional[JIRAUser] = None
    reporter: Optional[JIRAUser] = None
    
    # Project context
    project: JIRAProject
    
    # Timing and estimation
    created: datetime
    updated: datetime
    due_date: Optional[datetime] = None
    resolution_date: Optional[datetime] = None
    
    # Story points and estimation
    story_points: Optional[float] = None
    original_estimate: Optional[int] = None  # seconds
    remaining_estimate: Optional[int] = None  # seconds
    time_spent: Optional[int] = None  # seconds
    
    # Labels and components
    labels: List[str] = []
    components: List[str] = []
    fix_versions: List[str] = []
    
    # Custom fields for workload analysis
    complexity: Optional[int] = Field(None, ge=1, le=5, description="Complexity rating 1-5")
    required_skills: List[str] = []
    epic_link: Optional[str] = None
    
    # URLs and links
    url: Optional[str] = None
    
    @validator('story_points')
    def validate_story_points(cls, v):
        if v is not None and v < 0:
            raise ValueError('Story points must be non-negative')
        return v
    
    @validator('complexity')
    def validate_complexity(cls, v):
        if v is not None and not 1 <= v <= 5:
            raise ValueError('Complexity must be between 1 and 5')
        return v


class JIRASprint(BaseModel):
    """JIRA sprint model"""
    id: str
    name: str
    state: str  # "active", "closed", "future"
    board_id: str
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    complete_date: Optional[datetime] = None
    goal: Optional[str] = None


class JIRAWorklog(BaseModel):
    """JIRA worklog entry"""
    id: str
    author: JIRAUser
    time_spent: int  # seconds
    started: datetime
    comment: Optional[str] = None


class JIRABoard(BaseModel):
    """JIRA board model"""
    id: str
    name: str
    type: str  # "scrum", "kanban"
    project_key: str
    location: Optional[str] = None


class JIRAQueryParams(BaseModel):
    """Parameters for JIRA queries"""
    project_keys: Optional[List[str]] = None
    assignee: Optional[str] = None
    status: Optional[List[str]] = None
    priority: Optional[List[str]] = None
    issue_type: Optional[List[str]] = None
    labels: Optional[List[str]] = None
    sprint_id: Optional[str] = None
    max_results: int = Field(default=50, le=500)  # PRD constraint
    start_at: int = Field(default=0, ge=0)
    updated_since: Optional[datetime] = None
    jql: Optional[str] = None  # Custom JQL query
    
    @validator('max_results')
    def validate_max_results(cls, v):
        if v > 500:  # PRD requirement: support up to 500 tasks
            raise ValueError('max_results cannot exceed 500')
        return v


class JIRAQueryResult(BaseModel):
    """Result of JIRA query"""
    issues: List[JIRAIssue]
    total: int
    start_at: int
    max_results: int
    expand: Optional[str] = None
    query_time_ms: int


class WorkloadSummary(BaseModel):
    """Workload summary for a user or team"""
    assignee: str
    assignee_display_name: str
    total_issues: int
    story_points: float
    estimated_hours: float
    remaining_hours: float
    
    # Issue breakdown by status
    issues_by_status: Dict[str, int] = {}
    
    # Issue breakdown by priority
    issues_by_priority: Dict[str, int] = {}
    
    # Complexity analysis
    avg_complexity: float = 0.0
    high_complexity_count: int = 0
    
    # Time analysis
    overdue_issues: int = 0
    due_this_week: int = 0


class TeamWorkloadAnalysis(BaseModel):
    """Team-level workload analysis"""
    project_key: str
    analysis_timestamp: datetime
    total_issues: int
    total_story_points: float
    
    # Individual workloads
    individual_workloads: List[WorkloadSummary] = []
    
    # Team metrics
    workload_variance: float = 0.0  # Variance in story points across team
    bottlenecks: List[str] = []  # Overloaded developers
    underutilized: List[str] = []  # Developers with low workload
    
    # Skill gaps
    required_skills: Dict[str, int] = {}  # skill -> issue count
    available_skills: Dict[str, List[str]] = {}  # developer -> skills
    skill_gaps: List[str] = []  # Skills needed but not available
    
    # Priority distribution
    critical_issues: int = 0
    high_priority_issues: int = 0
    
    # Recommendations
    recommendations: List[str] = []