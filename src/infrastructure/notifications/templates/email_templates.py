"""
Email templates for resource allocation notifications
HTML and text templates for different notification types
"""

from typing import Dict, Any, Optional
from datetime import datetime
from jinja2 import Template


class EmailTemplates:
    """Email template manager with Jinja2 templates"""
    
    @staticmethod
    def get_base_template() -> str:
        """Base HTML template for all emails"""
        return """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ subject }}</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 600px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f4f4f4;
        }
        .container {
            background-color: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 0 10px rgba(0,0,0,0.1);
        }
        .header {
            text-align: center;
            border-bottom: 2px solid #007cba;
            padding-bottom: 20px;
            margin-bottom: 30px;
        }
        .header h1 {
            color: #007cba;
            margin: 0;
            font-size: 24px;
        }
        .content {
            margin-bottom: 30px;
        }
        .highlight {
            background-color: #e7f3ff;
            border-left: 4px solid #007cba;
            padding: 15px;
            margin: 20px 0;
        }
        .warning {
            background-color: #fff3cd;
            border-left: 4px solid #ffc107;
            padding: 15px;
            margin: 20px 0;
        }
        .success {
            background-color: #d4edda;
            border-left: 4px solid #28a745;
            padding: 15px;
            margin: 20px 0;
        }
        .issue-list {
            background-color: #f8f9fa;
            border: 1px solid #dee2e6;
            border-radius: 5px;
            padding: 15px;
            margin: 15px 0;
        }
        .issue-item {
            margin: 10px 0;
            padding: 10px;
            border-bottom: 1px solid #dee2e6;
        }
        .issue-item:last-child {
            border-bottom: none;
        }
        .button {
            display: inline-block;
            background-color: #007cba;
            color: white;
            padding: 12px 25px;
            text-decoration: none;
            border-radius: 5px;
            margin: 10px 5px;
            font-weight: bold;
        }
        .button:hover {
            background-color: #005a87;
        }
        .button.accept {
            background-color: #28a745;
        }
        .button.reject {
            background-color: #dc3545;
        }
        .footer {
            border-top: 1px solid #dee2e6;
            padding-top: 20px;
            text-align: center;
            color: #666;
            font-size: 12px;
        }
        .metrics {
            display: flex;
            justify-content: space-around;
            margin: 20px 0;
        }
        .metric {
            text-align: center;
            padding: 10px;
        }
        .metric-value {
            font-size: 24px;
            font-weight: bold;
            color: #007cba;
        }
        .metric-label {
            font-size: 12px;
            color: #666;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🔄 JIRA Resource Allocation System</h1>
            <p>Intelligent Workload Management</p>
        </div>
        
        <div class="content">
            {{ content }}
        </div>
        
        <div class="footer">
            <p>This is an automated message from the JIRA Resource Allocation System.</p>
            <p>Generated at {{ timestamp }}</p>
            <p>For questions or support, please contact your system administrator.</p>
        </div>
    </div>
</body>
</html>
        """.strip()
    
    @staticmethod
    def get_workload_analysis_template() -> str:
        """Template for workload analysis notifications"""
        content = """
        <h2>📊 Workload Analysis Results</h2>
        
        <p>Dear {{ recipient_name }},</p>
        
        <p>The AI-powered workload analysis for project <strong>{{ project_key }}</strong> has been completed. Here are the key findings:</p>
        
        <div class="metrics">
            <div class="metric">
                <div class="metric-value">{{ total_issues }}</div>
                <div class="metric-label">Total Issues</div>
            </div>
            <div class="metric">
                <div class="metric-value">{{ total_story_points }}</div>
                <div class="metric-label">Story Points</div>
            </div>
            <div class="metric">
                <div class="metric-value">{{ team_size }}</div>
                <div class="metric-label">Team Members</div>
            </div>
            <div class="metric">
                <div class="metric-value">{{ workload_variance|round(1) }}</div>
                <div class="metric-label">Workload Variance</div>
            </div>
        </div>
        
        {% if bottlenecks %}
        <div class="warning">
            <h3>⚠️ Bottlenecks Detected</h3>
            <p>The following team members appear to be overloaded:</p>
            <ul>
                {% for bottleneck in bottlenecks %}
                <li><strong>{{ bottleneck }}</strong></li>
                {% endfor %}
            </ul>
        </div>
        {% endif %}
        
        {% if underutilized %}
        <div class="highlight">
            <h3>💡 Underutilized Resources</h3>
            <p>The following team members have capacity for additional work:</p>
            <ul>
                {% for member in underutilized %}
                <li><strong>{{ member }}</strong></li>
                {% endfor %}
            </ul>
        </div>
        {% endif %}
        
        {% if recommendations %}
        <div class="success">
            <h3>🎯 AI Recommendations</h3>
            <ul>
                {% for recommendation in recommendations %}
                <li>{{ recommendation }}</li>
                {% endfor %}
            </ul>
        </div>
        {% endif %}
        
        <p>This analysis was performed using Mistral 7B AI model and is based on current JIRA data.</p>
        
        <div style="text-align: center; margin: 30px 0;">
            <a href="{{ jira_project_url }}" class="button">View Project in JIRA</a>
            <a href="{{ analysis_details_url }}" class="button">View Detailed Analysis</a>
        </div>
        """
        
        return content
    
    @staticmethod
    def get_reallocation_suggestion_template() -> str:
        """Template for resource reallocation suggestions"""
        content = """
        <h2>🔄 Resource Reallocation Suggestion</h2>
        
        <p>Dear {{ recipient_name }},</p>
        
        <p>The AI system has identified a resource allocation opportunity that could improve team productivity:</p>
        
        <div class="highlight">
            <h3>📋 Issue Details</h3>
            <p><strong>Issue:</strong> <a href="{{ issue_url }}">{{ issue_key }} - {{ issue_summary }}</a></p>
            <p><strong>Priority:</strong> {{ issue_priority }}</p>
            <p><strong>Story Points:</strong> {{ story_points }}</p>
            <p><strong>Current Assignee:</strong> {{ current_assignee }}</p>
        </div>
        
        <div class="success">
            <h3>💡 AI Recommendation</h3>
            <p><strong>Suggested Action:</strong> {{ allocation_type }}</p>
            {% if suggested_assignee %}
            <p><strong>Suggested Assignee:</strong> {{ suggested_assignee }}</p>
            {% endif %}
            <p><strong>Confidence Score:</strong> {{ confidence_score }}%</p>
        </div>
        
        <div class="issue-list">
            <h4>🤖 AI Reasoning</h4>
            <p>{{ reasoning }}</p>
        </div>
        
        {% if workload_impact %}
        <div class="highlight">
            <h4>📈 Expected Impact</h4>
            <p>{{ workload_impact }}</p>
        </div>
        {% endif %}
        
        <div style="text-align: center; margin: 30px 0;">
            <a href="{{ accept_url }}" class="button accept">✅ Accept Suggestion</a>
            <a href="{{ reject_url }}" class="button reject">❌ Reject Suggestion</a>
            <a href="{{ issue_url }}" class="button">🔗 View Issue</a>
        </div>
        
        <p><em>This suggestion was generated based on current workload analysis and team capacity.</em></p>
        """
        
        return content
    
    @staticmethod
    def get_urgent_reallocation_template() -> str:
        """Template for urgent reallocation notifications"""
        content = """
        <h2>🚨 Urgent: Critical Resource Reallocation Needed</h2>
        
        <p>Dear {{ recipient_name }},</p>
        
        <p>The AI system has detected a critical situation requiring immediate attention:</p>
        
        <div class="warning">
            <h3>⚠️ Critical Issues Detected</h3>
            <p>{{ critical_issue_count }} critical/high priority issues need immediate attention.</p>
            {% if blocked_issues %}
            <p>{{ blocked_issues }} issues are currently blocked.</p>
            {% endif %}
        </div>
        
        <div class="issue-list">
            <h4>🔥 Critical Issues</h4>
            {% for issue in critical_issues %}
            <div class="issue-item">
                <strong><a href="{{ issue.url }}">{{ issue.key }}</a></strong> - {{ issue.summary }}<br>
                <small>Assignee: {{ issue.assignee or 'Unassigned' }} | Due: {{ issue.due_date or 'No due date' }}</small>
            </div>
            {% endfor %}
        </div>
        
        <div class="success">
            <h3>🎯 Immediate Actions Recommended</h3>
            <ul>
                {% for action in immediate_actions %}
                <li>{{ action }}</li>
                {% endfor %}
            </ul>
        </div>
        
        <div style="text-align: center; margin: 30px 0;">
            <a href="{{ emergency_dashboard_url }}" class="button" style="background-color: #dc3545;">🚨 Emergency Dashboard</a>
            <a href="{{ jira_project_url }}" class="button">📋 View Project</a>
        </div>
        
        <p><strong>This requires immediate manager attention to prevent project delays.</strong></p>
        """
        
        return content
    
    @staticmethod
    def get_summary_report_template() -> str:
        """Template for daily/weekly summary reports"""
        content = """
        <h2>📈 Resource Allocation Summary Report</h2>
        
        <p>Dear {{ recipient_name }},</p>
        
        <p>Here's your {{ report_period }} summary for project <strong>{{ project_key }}</strong>:</p>
        
        <div class="metrics">
            <div class="metric">
                <div class="metric-value">{{ suggestions_made }}</div>
                <div class="metric-label">Suggestions Made</div>
            </div>
            <div class="metric">
                <div class="metric-value">{{ suggestions_accepted }}</div>
                <div class="metric-label">Accepted</div>
            </div>
            <div class="metric">
                <div class="metric-value">{{ suggestions_implemented }}</div>
                <div class="metric-label">Implemented</div>
            </div>
            <div class="metric">
                <div class="metric-value">{{ acceptance_rate|round(1) }}%</div>
                <div class="metric-label">Acceptance Rate</div>
            </div>
        </div>
        
        {% if achievements %}
        <div class="success">
            <h3>🎉 Achievements</h3>
            <ul>
                {% for achievement in achievements %}
                <li>{{ achievement }}</li>
                {% endfor %}
            </ul>
        </div>
        {% endif %}
        
        {% if team_performance %}
        <div class="highlight">
            <h3>👥 Team Performance</h3>
            <p><strong>Workload Variance Improvement:</strong> {{ workload_improvement }}%</p>
            <p><strong>Average Response Time:</strong> {{ avg_response_time }} seconds</p>
            <p><strong>Most Productive Developer:</strong> {{ top_performer }}</p>
        </div>
        {% endif %}
        
        {% if upcoming_deadlines %}
        <div class="warning">
            <h3>📅 Upcoming Deadlines</h3>
            <div class="issue-list">
                {% for deadline in upcoming_deadlines %}
                <div class="issue-item">
                    <strong>{{ deadline.issue_key }}</strong> - Due {{ deadline.due_date }}<br>
                    <small>Assignee: {{ deadline.assignee }} | Priority: {{ deadline.priority }}</small>
                </div>
                {% endfor %}
            </div>
        </div>
        {% endif %}
        
        <div style="text-align: center; margin: 30px 0;">
            <a href="{{ detailed_report_url }}" class="button">📊 View Detailed Report</a>
            <a href="{{ jira_project_url }}" class="button">📋 View Project</a>
        </div>
        """
        
        return content
    
    @staticmethod
    def get_feedback_confirmation_template() -> str:
        """Template for manager feedback confirmation"""
        content = """
        <h2>✅ Feedback Received - Action Confirmed</h2>
        
        <p>Dear {{ recipient_name }},</p>
        
        <p>Thank you for your feedback on the resource allocation suggestion. We have processed your response:</p>
        
        <div class="highlight">
            <h3>📋 Original Suggestion</h3>
            <p><strong>Issue:</strong> <a href="{{ issue_url }}">{{ issue_key }} - {{ issue_summary }}</a></p>
            <p><strong>AI Suggestion:</strong> {{ original_suggestion }}</p>
            <p><strong>Your Decision:</strong> <span style="font-weight: bold; color: {% if decision == 'ACCEPT' %}#28a745{% elif decision == 'REJECT' %}#dc3545{% else %}#ffc107{% endif %};">{{ decision }}</span></p>
        </div>
        
        {% if decision == 'ACCEPT' %}
        <div class="success">
            <h3>🎯 Implementation Status</h3>
            <p><strong>Status:</strong> {{ implementation_status }}</p>
            {% if new_assignee %}
            <p><strong>New Assignee:</strong> {{ new_assignee }}</p>
            {% endif %}
            {% if updated_priority %}
            <p><strong>Updated Priority:</strong> {{ updated_priority }}</p>
            {% endif %}
            <p><strong>Implementation Time:</strong> {{ implementation_time }}</p>
        </div>
        {% elif decision == 'REJECT' %}
        <div class="warning">
            <h3>📝 Feedback Noted</h3>
            <p>Your rejection has been recorded and will help improve future AI suggestions.</p>
            {% if rejection_reason %}
            <p><strong>Reason:</strong> {{ rejection_reason }}</p>
            {% endif %}
        </div>
        {% elif decision == 'MODIFY' %}
        <div class="highlight">
            <h3>🔄 Modified Implementation</h3>
            <p><strong>Your Modifications:</strong> {{ modifications }}</p>
            <p><strong>Implementation Status:</strong> {{ implementation_status }}</p>
        </div>
        {% endif %}
        
        <div style="text-align: center; margin: 30px 0;">
            <a href="{{ issue_url }}" class="button">🔗 View Updated Issue</a>
            <a href="{{ jira_project_url }}" class="button">📋 View Project</a>
        </div>
        
        <p><em>Thank you for helping improve our AI-powered resource allocation system!</em></p>
        """
        
        return content
    
    @staticmethod
    def get_system_error_template() -> str:
        """Template for system error notifications"""
        content = """
        <h2>⚠️ System Alert - Service Issue Detected</h2>
        
        <p>Dear {{ recipient_name }},</p>
        
        <p>The JIRA Resource Allocation System has detected an issue that may impact service:</p>
        
        <div class="warning">
            <h3>🔧 Issue Details</h3>
            <p><strong>Component:</strong> {{ component_name }}</p>
            <p><strong>Error Type:</strong> {{ error_type }}</p>
            <p><strong>Severity:</strong> <span style="font-weight: bold; color: {% if severity == 'CRITICAL' %}#dc3545{% elif severity == 'HIGH' %}#fd7e14{% elif severity == 'MEDIUM' %}#ffc107{% else %}#6c757d{% endif %};">{{ severity }}</span></p>
            <p><strong>First Detected:</strong> {{ error_time }}</p>
        </div>
        
        {% if error_details %}
        <div class="issue-list">
            <h4>📋 Error Details</h4>
            <p>{{ error_details }}</p>
        </div>
        {% endif %}
        
        {% if recovery_actions %}
        <div class="highlight">
            <h3>🔄 Recovery Actions Taken</h3>
            <ul>
                {% for action in recovery_actions %}
                <li>{{ action }}</li>
                {% endfor %}
            </ul>
        </div>
        {% endif %}
        
        {% if manual_actions_required %}
        <div class="success">
            <h3>👤 Manual Actions Required</h3>
            <ul>
                {% for action in manual_actions_required %}
                <li>{{ action }}</li>
                {% endfor %}
            </ul>
        </div>
        {% endif %}
        
        <div style="text-align: center; margin: 30px 0;">
            {% if dashboard_url %}
            <a href="{{ dashboard_url }}" class="button">📊 System Dashboard</a>
            {% endif %}
            {% if logs_url %}
            <a href="{{ logs_url }}" class="button">📋 View Logs</a>
            {% endif %}
        </div>
        
        <p><strong>Impact:</strong> {{ impact_description }}</p>
        <p><em>This is an automated alert. Please investigate promptly to ensure continued service.</em></p>
        """
        
        return content
    
    @staticmethod
    def get_welcome_setup_template() -> str:
        """Template for system setup and welcome messages"""
        content = """
        <h2>🎉 Welcome to JIRA Resource Allocation System</h2>
        
        <p>Dear {{ recipient_name }},</p>
        
        <p>Welcome to the AI-powered JIRA Resource Allocation System! Your account has been successfully configured for project <strong>{{ project_key }}</strong>.</p>
        
        <div class="success">
            <h3>✅ System Configuration</h3>
            <p><strong>Project:</strong> {{ project_name }} ({{ project_key }})</p>
            <p><strong>Team Size:</strong> {{ team_size }} members</p>
            <p><strong>AI Model:</strong> Mistral 7B Instruct</p>
            <p><strong>Analysis Frequency:</strong> {{ analysis_frequency }}</p>
        </div>
        
        <div class="highlight">
            <h3>🚀 What's Next?</h3>
            <ul>
                <li><strong>Automatic Analysis:</strong> The system will analyze your project workload {{ analysis_frequency }}</li>
                <li><strong>Smart Notifications:</strong> You'll receive AI-powered suggestions for resource optimization</li>
                <li><strong>Feedback Loop:</strong> Your feedback helps improve future recommendations</li>
                <li><strong>Real-time Monitoring:</strong> Track system performance and team productivity</li>
            </ul>
        </div>
        
        <div class="warning">
            <h3>📧 Email Preferences</h3>
            <p>You'll receive notifications for:</p>
            <ul>
                {% for pref in email_preferences %}
                <li>{{ pref }}</li>
                {% endfor %}
            </ul>
            <p><small>You can modify these preferences in your account settings.</small></p>
        </div>
        
        <div style="text-align: center; margin: 30px 0;">
            <a href="{{ dashboard_url }}" class="button">📊 View Dashboard</a>
            <a href="{{ settings_url }}" class="button">⚙️ Account Settings</a>
            <a href="{{ help_url }}" class="button">📚 Help & Documentation</a>
        </div>
        
        <p>If you have any questions or need assistance, please don't hesitate to contact our support team.</p>
        <p><em>Get ready to experience intelligent workload management!</em></p>
        """
        
        return content


class NotificationTemplateEngine:
    """Template engine for generating notification content"""
    
    def __init__(self):
        self.templates = EmailTemplates()
    
    def render_workload_analysis(self, data: Dict[str, Any]) -> Dict[str, str]:
        """Render workload analysis notification"""
        base_template = Template(self.templates.get_base_template())
        content_template = Template(self.templates.get_workload_analysis_template())
        
        # Render content
        content_html = content_template.render(**data)
        
        # Render full email
        full_html = base_template.render(
            subject=f"Workload Analysis: {data.get('project_key', 'Project')}",
            content=content_html,
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")
        )
        
        # Generate plain text version
        text_content = self._html_to_text(full_html)
        
        return {
            "html": full_html,
            "text": text_content,
            "subject": f"📊 Workload Analysis Results - {data.get('project_key', 'Project')}"
        }
    
    def render_reallocation_suggestion(self, data: Dict[str, Any]) -> Dict[str, str]:
        """Render reallocation suggestion notification"""
        base_template = Template(self.templates.get_base_template())
        content_template = Template(self.templates.get_reallocation_suggestion_template())
        
        # Render content
        content_html = content_template.render(**data)
        
        # Render full email
        full_html = base_template.render(
            subject=f"Resource Reallocation Suggestion: {data.get('issue_key', 'Issue')}",
            content=content_html,
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")
        )
        
        # Generate plain text version
        text_content = self._html_to_text(full_html)
        
        return {
            "html": full_html,
            "text": text_content,
            "subject": f"🔄 Resource Suggestion: {data.get('issue_key', 'Issue')} - {data.get('issue_summary', '')[:50]}..."
        }
    
    def render_urgent_reallocation(self, data: Dict[str, Any]) -> Dict[str, str]:
        """Render urgent reallocation notification"""
        base_template = Template(self.templates.get_base_template())
        content_template = Template(self.templates.get_urgent_reallocation_template())
        
        # Render content
        content_html = content_template.render(**data)
        
        # Render full email
        full_html = base_template.render(
            subject=f"URGENT: Critical Resource Reallocation - {data.get('project_key', 'Project')}",
            content=content_html,
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")
        )
        
        # Generate plain text version
        text_content = self._html_to_text(full_html)
        
        return {
            "html": full_html,
            "text": text_content,
            "subject": f"🚨 URGENT: Critical Issues in {data.get('project_key', 'Project')}"
        }
    
    def render_summary_report(self, data: Dict[str, Any]) -> Dict[str, str]:
        """Render summary report notification"""
        base_template = Template(self.templates.get_base_template())
        content_template = Template(self.templates.get_summary_report_template())
        
        # Render content
        content_html = content_template.render(**data)
        
        # Render full email
        full_html = base_template.render(
            subject=f"Resource Allocation Summary - {data.get('project_key', 'Project')}",
            content=content_html,
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")
        )
        
        # Generate plain text version
        text_content = self._html_to_text(full_html)
        
        return {
            "html": full_html,
            "text": text_content,
            "subject": f"📈 {data.get('report_period', 'Weekly')} Summary - {data.get('project_key', 'Project')}"
        }
    
    def render_feedback_confirmation(self, data: Dict[str, Any]) -> Dict[str, str]:
        """Render manager feedback confirmation notification"""
        base_template = Template(self.templates.get_base_template())
        content_template = Template(self.templates.get_feedback_confirmation_template())
        
        # Render content
        content_html = content_template.render(**data)
        
        # Render full email
        full_html = base_template.render(
            subject=f"Feedback Confirmed - {data.get('issue_key', 'Issue')}",
            content=content_html,
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")
        )
        
        # Generate plain text version
        text_content = self._html_to_text(full_html)
        
        return {
            "html": full_html,
            "text": text_content,
            "subject": f"✅ Feedback Received: {data.get('decision', 'Action')} - {data.get('issue_key', 'Issue')}"
        }
    
    def render_system_error(self, data: Dict[str, Any]) -> Dict[str, str]:
        """Render system error notification"""
        base_template = Template(self.templates.get_base_template())
        content_template = Template(self.templates.get_system_error_template())
        
        # Render content
        content_html = content_template.render(**data)
        
        # Render full email
        full_html = base_template.render(
            subject=f"System Alert - {data.get('component_name', 'Component')} Issue",
            content=content_html,
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")
        )
        
        # Generate plain text version
        text_content = self._html_to_text(full_html)
        
        return {
            "html": full_html,
            "text": text_content,
            "subject": f"⚠️ {data.get('severity', 'ALERT')}: {data.get('component_name', 'System')} Error Detected"
        }
    
    def render_welcome_setup(self, data: Dict[str, Any]) -> Dict[str, str]:
        """Render welcome/setup notification"""
        base_template = Template(self.templates.get_base_template())
        content_template = Template(self.templates.get_welcome_setup_template())
        
        # Render content
        content_html = content_template.render(**data)
        
        # Render full email
        full_html = base_template.render(
            subject=f"Welcome to JIRA Resource Allocation - {data.get('project_key', 'Project')}",
            content=content_html,
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")
        )
        
        # Generate plain text version
        text_content = self._html_to_text(full_html)
        
        return {
            "html": full_html,
            "text": text_content,
            "subject": f"🎉 Welcome to AI Resource Allocation - {data.get('project_name', 'Project')}"
        }
    
    def _html_to_text(self, html: str) -> str:
        """Convert HTML to plain text (simplified)"""
        import re
        
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', '', html)
        
        # Clean up whitespace
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        
        # Add some basic formatting
        text = text.replace('🔄 JIRA Resource Allocation System', '\n=== JIRA Resource Allocation System ===\n')
        text = text.replace('📊', '\n--- ')
        text = text.replace('🔄', '\n--- ')
        text = text.replace('🚨', '\n!!! ')
        text = text.replace('📈', '\n--- ')
        
        return text