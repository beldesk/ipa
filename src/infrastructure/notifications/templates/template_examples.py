"""
Email Template Usage Examples
Demonstrates how to use each email template with proper data structures
"""

from typing import Dict, Any
from datetime import datetime, timedelta


class EmailTemplateExamples:
    """Examples for all email templates with sample data"""
    
    @staticmethod
    def workload_analysis_example() -> Dict[str, Any]:
        """Example data for workload analysis template"""
        return {
            "recipient_name": "John Smith",
            "project_key": "DEV-123",
            "total_issues": 45,
            "total_story_points": 128,
            "team_size": 8,
            "workload_variance": 2.3,
            "bottlenecks": [
                "Sarah Johnson (15 story points overloaded)",
                "Mike Chen (12 story points overloaded)"
            ],
            "underutilized": [
                "Alex Rodriguez (8 story points available)",
                "Emily Davis (5 story points available)"
            ],
            "recommendations": [
                "Redistribute 3 medium-priority tasks from Sarah to Alex",
                "Move 2 frontend tasks from Mike to Emily",
                "Consider reassigning QA tasks to balance testing workload"
            ],
            "jira_project_url": "https://company.atlassian.net/browse/DEV",
            "analysis_details_url": "http://localhost:8000/api/v1/analysis/DEV-123/details"
        }
    
    @staticmethod
    def reallocation_suggestion_example() -> Dict[str, Any]:
        """Example data for reallocation suggestion template"""
        return {
            "recipient_name": "Project Manager",
            "issue_key": "DEV-456",
            "issue_summary": "Implement user authentication API",
            "issue_priority": "High",
            "story_points": 8,
            "current_assignee": "Sarah Johnson",
            "allocation_type": "Reassign to different team member",
            "suggested_assignee": "Alex Rodriguez",
            "confidence_score": 87,
            "reasoning": "Alex Rodriguez has experience with authentication systems and currently has 8 story points of available capacity. Sarah Johnson is currently overloaded with 15 story points above recommended capacity.",
            "workload_impact": "This change will reduce Sarah's workload to optimal levels and utilize Alex's available capacity, improving overall team balance by 23%.",
            "issue_url": "https://company.atlassian.net/browse/DEV-456",
            "accept_url": "http://localhost:8000/api/v1/feedback/uuid-123/accept",
            "reject_url": "http://localhost:8000/api/v1/feedback/uuid-123/reject"
        }
    
    @staticmethod
    def urgent_reallocation_example() -> Dict[str, Any]:
        """Example data for urgent reallocation template"""
        return {
            "recipient_name": "Project Manager",
            "project_key": "DEV-123",
            "critical_issue_count": 5,
            "blocked_issues": 3,
            "critical_issues": [
                {
                    "key": "DEV-789",
                    "summary": "Production database connection failing",
                    "url": "https://company.atlassian.net/browse/DEV-789",
                    "assignee": "Sarah Johnson",
                    "due_date": "2024-01-15"
                },
                {
                    "key": "DEV-790",
                    "summary": "API authentication endpoint down",
                    "url": "https://company.atlassian.net/browse/DEV-790",
                    "assignee": None,
                    "due_date": None
                }
            ],
            "immediate_actions": [
                "Assign DEV-790 to available senior developer immediately",
                "Reassign 2 non-critical tasks from Sarah to reduce her workload",
                "Schedule emergency team meeting for tomorrow 9 AM",
                "Consider bringing in additional resources for production issues"
            ],
            "emergency_dashboard_url": "http://localhost:8000/emergency-dashboard",
            "jira_project_url": "https://company.atlassian.net/browse/DEV"
        }
    
    @staticmethod
    def summary_report_example() -> Dict[str, Any]:
        """Example data for summary report template"""
        return {
            "recipient_name": "Project Manager",
            "project_key": "DEV-123",
            "report_period": "Weekly",
            "suggestions_made": 12,
            "suggestions_accepted": 9,
            "suggestions_implemented": 8,
            "acceptance_rate": 75.0,
            "achievements": [
                "Reduced workload variance by 35% this week",
                "Eliminated all high-priority bottlenecks",
                "Improved team satisfaction score to 4.2/5",
                "Completed 23 story points ahead of schedule"
            ],
            "team_performance": {
                "workload_improvement": 35,
                "avg_response_time": 180,
                "top_performer": "Alex Rodriguez"
            },
            "upcoming_deadlines": [
                {
                    "issue_key": "DEV-800",
                    "due_date": "2024-01-20",
                    "assignee": "Emily Davis",
                    "priority": "High"
                },
                {
                    "issue_key": "DEV-801",
                    "due_date": "2024-01-22",
                    "assignee": "Mike Chen",
                    "priority": "Medium"
                }
            ],
            "detailed_report_url": "http://localhost:8000/api/v1/reports/DEV-123/weekly",
            "jira_project_url": "https://company.atlassian.net/browse/DEV"
        }
    
    @staticmethod
    def feedback_confirmation_example() -> Dict[str, Any]:
        """Example data for feedback confirmation template"""
        return {
            "recipient_name": "Project Manager",
            "issue_key": "DEV-456",
            "issue_summary": "Implement user authentication API",
            "original_suggestion": "Reassign from Sarah Johnson to Alex Rodriguez",
            "decision": "ACCEPT",
            "implementation_status": "Completed successfully",
            "new_assignee": "Alex Rodriguez",
            "updated_priority": "High",
            "implementation_time": "2024-01-15 14:30:00 UTC",
            "issue_url": "https://company.atlassian.net/browse/DEV-456",
            "jira_project_url": "https://company.atlassian.net/browse/DEV"
        }
    
    @staticmethod
    def feedback_confirmation_reject_example() -> Dict[str, Any]:
        """Example data for feedback confirmation (reject) template"""
        return {
            "recipient_name": "Project Manager",
            "issue_key": "DEV-457",
            "issue_summary": "Refactor legacy payment system",
            "original_suggestion": "Reassign from Mike Chen to Emily Davis",
            "decision": "REJECT",
            "rejection_reason": "Emily doesn't have experience with payment systems. Mike should continue with this task.",
            "issue_url": "https://company.atlassian.net/browse/DEV-457",
            "jira_project_url": "https://company.atlassian.net/browse/DEV"
        }
    
    @staticmethod
    def system_error_example() -> Dict[str, Any]:
        """Example data for system error template"""
        return {
            "recipient_name": "System Administrator",
            "component_name": "JIRA Connector Agent",
            "error_type": "Authentication Failure",
            "severity": "HIGH",
            "error_time": "2024-01-15 10:45:00 UTC",
            "error_details": "JIRA API authentication failed after 3 retry attempts. Token may have expired or been revoked.",
            "recovery_actions": [
                "Attempted automatic token refresh",
                "Switched to backup authentication method",
                "Temporarily disabled automatic analysis"
            ],
            "manual_actions_required": [
                "Verify JIRA API token in environment configuration",
                "Check JIRA user permissions for API access",
                "Restart JIRA Connector Agent after token update"
            ],
            "impact_description": "Automatic workload analysis is temporarily disabled. Manual analysis can still be triggered.",
            "dashboard_url": "http://localhost:8000/admin/dashboard",
            "logs_url": "http://localhost:8000/admin/logs?component=jira_connector"
        }
    
    @staticmethod
    def welcome_setup_example() -> Dict[str, Any]:
        """Example data for welcome/setup template"""
        return {
            "recipient_name": "Jane Thompson",
            "project_key": "NEW-001",
            "project_name": "Mobile App Development",
            "team_size": 6,
            "analysis_frequency": "daily at 9:00 AM",
            "email_preferences": [
                "Workload analysis results",
                "Resource reallocation suggestions",
                "Urgent notifications for critical issues",
                "Weekly summary reports"
            ],
            "dashboard_url": "http://localhost:8000/dashboard",
            "settings_url": "http://localhost:8000/settings",
            "help_url": "http://localhost:8000/help"
        }
    
    @staticmethod
    def get_all_examples() -> Dict[str, Dict[str, Any]]:
        """Get all template examples"""
        return {
            "workload_analysis": EmailTemplateExamples.workload_analysis_example(),
            "reallocation_suggestion": EmailTemplateExamples.reallocation_suggestion_example(),
            "urgent_reallocation": EmailTemplateExamples.urgent_reallocation_example(),
            "summary_report": EmailTemplateExamples.summary_report_example(),
            "feedback_confirmation_accept": EmailTemplateExamples.feedback_confirmation_example(),
            "feedback_confirmation_reject": EmailTemplateExamples.feedback_confirmation_reject_example(),
            "system_error": EmailTemplateExamples.system_error_example(),
            "welcome_setup": EmailTemplateExamples.welcome_setup_example()
        }