# 📧 Email Templates Documentation

This document provides comprehensive information about all email templates available in the JIRA Resource Allocation & Notification System.

## 📋 Overview

The system includes **7 professionally designed email templates** for various notification scenarios:

1. **Workload Analysis** - Analysis results and recommendations
2. **Reallocation Suggestion** - Individual AI-powered suggestions  
3. **Urgent Reallocation** - Critical issues requiring immediate attention
4. **Summary Report** - Periodic performance reports
5. **Feedback Confirmation** - Manager feedback acknowledgments
6. **System Error** - Technical alerts and error notifications
7. **Welcome Setup** - Onboarding and configuration confirmations

## 🎨 Template Design Features

### Professional Styling
- **Responsive Design**: Works on desktop and mobile devices
- **Modern UI**: Clean, professional appearance with branded colors
- **Consistent Layout**: Standardized header, content, and footer sections
- **Visual Hierarchy**: Clear typography and spacing for easy reading

### Interactive Elements
- **Action Buttons**: Accept/Reject for suggestions, View Links for JIRA
- **Color Coding**: Success (green), Warning (yellow), Error (red), Info (blue)
- **Metrics Display**: Visual cards for key performance indicators
- **Issue Lists**: Formatted tables for issue details

## 📧 Template Catalog

### 1. Workload Analysis Template

**Purpose**: Notify managers of completed workload analysis with findings and recommendations.

**Template Type**: `workload_analysis`

**Key Features**:
- Team workload metrics display
- Bottleneck identification
- Underutilized resource highlighting
- AI-generated recommendations
- Links to JIRA project and detailed analysis

**Required Variables**:
```python
{
    "recipient_name": str,           # Manager's name
    "project_key": str,              # JIRA project key
    "total_issues": int,             # Total number of issues
    "total_story_points": int,       # Total story points
    "team_size": int,                # Number of team members
    "workload_variance": float,      # Workload distribution variance
    "bottlenecks": List[str],        # Overloaded team members (optional)
    "underutilized": List[str],      # Available team members (optional)
    "recommendations": List[str],    # AI recommendations (optional)
    "jira_project_url": str,         # Link to JIRA project
    "analysis_details_url": str      # Link to detailed analysis
}
```

### 2. Reallocation Suggestion Template

**Purpose**: Present individual AI-powered resource allocation suggestions with accept/reject options.

**Template Type**: `reallocation_suggestion`

**Key Features**:
- Issue details with priority and story points
- Current and suggested assignee information
- AI reasoning explanation
- Confidence score display
- Accept/Reject/View action buttons

**Required Variables**:
```python
{
    "recipient_name": str,           # Manager's name
    "issue_key": str,                # JIRA issue key
    "issue_summary": str,            # Issue title/summary
    "issue_priority": str,           # Issue priority level
    "story_points": int,             # Issue story points
    "current_assignee": str,         # Current assignee name
    "allocation_type": str,          # Type of allocation change
    "suggested_assignee": str,       # Suggested new assignee (optional)
    "confidence_score": int,         # AI confidence (0-100)
    "reasoning": str,                # AI reasoning explanation
    "workload_impact": str,          # Expected impact description (optional)
    "issue_url": str,                # Link to JIRA issue
    "accept_url": str,               # Accept suggestion endpoint
    "reject_url": str                # Reject suggestion endpoint
}
```

### 3. Urgent Reallocation Template

**Purpose**: Alert managers to critical issues requiring immediate resource reallocation.

**Template Type**: `urgent_reallocation`

**Key Features**:
- Critical issue count and blocked issues
- Detailed critical issue list
- Immediate action recommendations
- Emergency dashboard access
- High-visibility warning styling

**Required Variables**:
```python
{
    "recipient_name": str,           # Manager's name
    "project_key": str,              # JIRA project key
    "critical_issue_count": int,     # Number of critical issues
    "blocked_issues": int,           # Number of blocked issues (optional)
    "critical_issues": List[Dict],   # Critical issue details
    "immediate_actions": List[str],  # Recommended immediate actions
    "emergency_dashboard_url": str,  # Emergency dashboard link
    "jira_project_url": str          # JIRA project link
}
```

**Critical Issues Structure**:
```python
{
    "key": str,                      # Issue key (e.g., "DEV-123")
    "summary": str,                  # Issue summary
    "url": str,                      # Direct link to issue
    "assignee": str,                 # Current assignee (can be None)
    "due_date": str                  # Due date (can be None)
}
```

### 4. Summary Report Template

**Purpose**: Provide periodic performance reports with metrics and achievements.

**Template Type**: `summary_report`

**Key Features**:
- Suggestion metrics and acceptance rates
- Achievement highlights
- Team performance indicators
- Upcoming deadline alerts
- Links to detailed reports

**Required Variables**:
```python
{
    "recipient_name": str,           # Manager's name
    "project_key": str,              # JIRA project key
    "report_period": str,            # Report period (e.g., "Weekly")
    "suggestions_made": int,         # Total suggestions made
    "suggestions_accepted": int,     # Accepted suggestions
    "suggestions_implemented": int,  # Implemented suggestions
    "acceptance_rate": float,        # Acceptance rate percentage
    "achievements": List[str],       # Achievement list (optional)
    "team_performance": Dict,        # Team performance data (optional)
    "upcoming_deadlines": List[Dict], # Upcoming deadlines (optional)
    "detailed_report_url": str,      # Detailed report link
    "jira_project_url": str          # JIRA project link
}
```

### 5. Feedback Confirmation Template

**Purpose**: Confirm receipt and processing of manager feedback on suggestions.

**Template Type**: `feedback_confirmation`

**Key Features**:
- Original suggestion recap
- Manager decision display with color coding
- Implementation status for accepted suggestions
- Feedback reasoning for rejected suggestions
- Action completion confirmation

**Required Variables**:
```python
{
    "recipient_name": str,           # Manager's name
    "issue_key": str,                # JIRA issue key
    "issue_summary": str,            # Issue summary
    "original_suggestion": str,      # Original AI suggestion
    "decision": str,                 # ACCEPT, REJECT, or MODIFY
    "implementation_status": str,    # Implementation status (optional)
    "new_assignee": str,             # New assignee if implemented (optional)
    "updated_priority": str,         # Updated priority (optional)
    "implementation_time": str,      # When implemented (optional)
    "rejection_reason": str,         # Rejection reason (optional)
    "modifications": str,            # Modification details (optional)
    "issue_url": str,                # JIRA issue link
    "jira_project_url": str          # JIRA project link
}
```

### 6. System Error Template

**Purpose**: Alert administrators to system errors and technical issues.

**Template Type**: `system_error`

**Key Features**:
- Error details with severity color coding
- Component and error type identification
- Recovery actions taken display
- Manual action requirements
- System impact assessment

**Required Variables**:
```python
{
    "recipient_name": str,           # Administrator's name
    "component_name": str,           # Affected component
    "error_type": str,               # Type of error
    "severity": str,                 # CRITICAL, HIGH, MEDIUM, LOW
    "error_time": str,               # When error occurred
    "error_details": str,            # Detailed error description (optional)
    "recovery_actions": List[str],   # Automatic recovery actions (optional)
    "manual_actions_required": List[str], # Required manual actions (optional)
    "impact_description": str,       # Impact on system/users
    "dashboard_url": str,            # System dashboard link (optional)
    "logs_url": str                  # Logs page link (optional)
}
```

### 7. Welcome Setup Template

**Purpose**: Welcome new users and confirm system configuration.

**Template Type**: `welcome_setup`

**Key Features**:
- System configuration confirmation
- Feature overview and benefits
- Email preference settings
- Getting started guidance
- Help and support links

**Required Variables**:
```python
{
    "recipient_name": str,           # User's name
    "project_key": str,              # JIRA project key
    "project_name": str,             # Full project name
    "team_size": int,                # Number of team members
    "analysis_frequency": str,       # How often analysis runs
    "email_preferences": List[str],  # Enabled notification types
    "dashboard_url": str,            # Dashboard link
    "settings_url": str,             # Settings page link
    "help_url": str                  # Help documentation link
}
```

## 🔧 Usage Examples

### Sending a Workload Analysis Notification

```python
from app.agents.notification.templates.email_templates import NotificationTemplateEngine

template_engine = NotificationTemplateEngine()

# Prepare data
data = {
    "recipient_name": "John Smith",
    "project_key": "DEV-123",
    "total_issues": 45,
    "total_story_points": 128,
    "team_size": 8,
    "workload_variance": 2.3,
    "bottlenecks": ["Sarah Johnson (15 story points overloaded)"],
    "underutilized": ["Alex Rodriguez (8 story points available)"],
    "recommendations": ["Redistribute 3 tasks from Sarah to Alex"],
    "jira_project_url": "https://company.atlassian.net/browse/DEV",
    "analysis_details_url": "http://localhost:8000/api/v1/analysis/DEV-123"
}

# Render template
result = template_engine.render_workload_analysis(data)

# Result contains:
# result["html"]    - Full HTML email content
# result["text"]    - Plain text version
# result["subject"] - Email subject line
```

### Using the Notification Agent

```python
# Send via notification agent
await notification_agent._send_agent_message(
    "notification_agent",
    "send_workload_analysis",
    {
        "recipient_email": "manager@company.com",
        "recipient_name": "John Smith",
        "template_data": data
    }
)
```

## 🎨 Customization

### Template Styling

The templates use a consistent CSS style defined in the base template. Key styling classes:

- `.highlight` - Blue informational sections
- `.warning` - Yellow warning sections  
- `.success` - Green success sections
- `.issue-list` - Gray bordered issue containers
- `.metrics` - Flexbox metric display cards
- `.button` - Styled action buttons

### Adding Custom Templates

1. Add template method to `EmailTemplates` class
2. Add render method to `NotificationTemplateEngine` class  
3. Update notification agent template handling
4. Add message handler if needed
5. Update available templates list

## 🧪 Testing Templates

Use the provided test script to validate all templates:

```bash
# Test all templates
python test_email_templates.py

# Preview specific template
python test_email_templates.py workload_analysis
```

## 📊 Template Metrics

- **7 Total Templates** covering all notification scenarios
- **100% Test Coverage** with automated validation
- **Responsive Design** for mobile and desktop
- **Multi-format Output** (HTML + Plain Text)
- **Internationalization Ready** via template variables

## 🔗 Related Documentation

- [Notification Agent Documentation](../README.md#notification-agent)
- [Email Service Configuration](../../config/README.md#email-configuration)
- [API Documentation](../../../docs/api.md#notifications)
- [Template Examples](./template_examples.py)

---

*This documentation is automatically updated when templates are modified. Last updated: 2024-01-15*