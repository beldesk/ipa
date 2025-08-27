"""
Decision Engine for Resource Allocation
Implements business logic and rules for resource allocation decisions
"""

from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
import statistics
from loguru import logger


class AllocationDecisionType(str, Enum):
    """Types of allocation decisions"""
    REASSIGN = "reassign"
    PRIORITY_CHANGE = "priority_change"
    WORKLOAD_BALANCE = "workload_balance"
    SKILL_MATCH = "skill_match"
    URGENT_ESCALATION = "urgent_escalation"
    NO_ACTION = "no_action"


class UrgencyLevel(str, Enum):
    """Urgency levels for decisions"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class AllocationDecision:
    """Represents a resource allocation decision"""
    decision_type: AllocationDecisionType
    confidence: float
    urgency: UrgencyLevel
    reasoning: str
    expected_impact: str
    
    # Issue details
    issue_key: Optional[str] = None
    current_assignee: Optional[str] = None
    suggested_assignee: Optional[str] = None
    
    # Metrics
    workload_reduction: Optional[float] = None
    timeline_impact: Optional[int] = None  # days
    risk_factors: List[str] = None
    
    def __post_init__(self):
        if self.risk_factors is None:
            self.risk_factors = []


class ResourceAllocationDecisionEngine:
    """
    Decision engine for resource allocation
    Implements business rules and decision logic
    """
    
    def __init__(self):
        # Configuration thresholds
        self.max_story_points_per_person = 20.0  # Standard sprint capacity
        self.max_issues_per_person = 8
        self.high_variance_threshold = 15.0  # Story points variance
        self.overload_threshold = 1.5  # 150% of average
        self.underutil_threshold = 0.5  # 50% of average
        self.complexity_threshold = 4.0  # High complexity issues
        self.critical_priority_weight = 3.0
        self.due_date_urgency_days = 7
        
        # Skill matching weights
        self.skill_match_bonus = 0.2
        self.skill_mismatch_penalty = 0.3
        
        # Decision history for learning
        self.decision_history: List[AllocationDecision] = []
    
    def analyze_workload_distribution(
        self, 
        team_workload: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze team workload and identify issues"""
        
        individual_workloads = team_workload.get("individual_workloads", [])
        if not individual_workloads:
            return {"analysis": "No workload data available", "issues": []}
        
        # Calculate statistics
        story_points = [w["story_points"] for w in individual_workloads]
        issue_counts = [w["total_issues"] for w in individual_workloads]
        
        story_points_mean = statistics.mean(story_points)
        story_points_variance = statistics.variance(story_points) if len(story_points) > 1 else 0
        story_points_stdev = statistics.stdev(story_points) if len(story_points) > 1 else 0
        
        issues_mean = statistics.mean(issue_counts)
        
        # Identify problematic assignments
        overloaded_members = []
        underutilized_members = []
        high_complexity_members = []
        overdue_risk_members = []
        
        for workload in individual_workloads:
            assignee = workload["assignee"]
            story_points = workload["story_points"]
            total_issues = workload["total_issues"]
            avg_complexity = workload.get("avg_complexity", 1)
            overdue_issues = workload.get("overdue_issues", 0)
            
            # Check for overload
            if story_points > story_points_mean * self.overload_threshold:
                overloaded_members.append({
                    "assignee": assignee,
                    "story_points": story_points,
                    "overload_factor": story_points / story_points_mean,
                    "issues": total_issues
                })
            
            # Check for underutilization
            elif story_points < story_points_mean * self.underutil_threshold:
                underutilized_members.append({
                    "assignee": assignee,
                    "story_points": story_points,
                    "utilization_factor": story_points / story_points_mean,
                    "capacity": self.max_story_points_per_person - story_points
                })
            
            # Check for high complexity load
            if avg_complexity >= self.complexity_threshold:
                high_complexity_members.append({
                    "assignee": assignee,
                    "avg_complexity": avg_complexity,
                    "story_points": story_points
                })
            
            # Check for overdue risk
            if overdue_issues > 0:
                overdue_risk_members.append({
                    "assignee": assignee,
                    "overdue_issues": overdue_issues,
                    "total_issues": total_issues
                })
        
        analysis = {
            "statistics": {
                "team_size": len(individual_workloads),
                "total_story_points": sum(story_points),
                "avg_story_points": story_points_mean,
                "story_points_variance": story_points_variance,
                "story_points_stdev": story_points_stdev,
                "avg_issues": issues_mean
            },
            "issues": {
                "overloaded_members": overloaded_members,
                "underutilized_members": underutilized_members,
                "high_complexity_members": high_complexity_members,
                "overdue_risk_members": overdue_risk_members
            },
            "severity_assessment": self._assess_workload_severity(
                story_points_variance, overloaded_members, overdue_risk_members
            )
        }
        
        return analysis
    
    def generate_allocation_decisions(
        self,
        workload_analysis: Dict[str, Any],
        project_issues: List[Dict[str, Any]],
        ai_suggestions: Dict[str, Any]
    ) -> List[AllocationDecision]:
        """Generate specific allocation decisions based on analysis"""
        
        decisions = []
        
        # Get problem areas from analysis
        overloaded = workload_analysis["issues"]["overloaded_members"]
        underutilized = workload_analysis["issues"]["underutilized_members"]
        high_complexity = workload_analysis["issues"]["high_complexity_members"]
        overdue_risk = workload_analysis["issues"]["overdue_risk_members"]
        
        # 1. Handle critical/overdue issues first
        critical_decisions = self._handle_critical_issues(
            project_issues, overdue_risk, ai_suggestions
        )
        decisions.extend(critical_decisions)
        
        # 2. Address overloaded team members
        overload_decisions = self._handle_overloaded_members(
            overloaded, underutilized, project_issues, ai_suggestions
        )
        decisions.extend(overload_decisions)
        
        # 3. Optimize skill matching
        skill_decisions = self._optimize_skill_matching(
            project_issues, workload_analysis, ai_suggestions
        )
        decisions.extend(skill_decisions)
        
        # 4. Balance workload variance
        if workload_analysis["statistics"]["story_points_variance"] > self.high_variance_threshold:
            balance_decisions = self._balance_workload_variance(
                overloaded, underutilized, project_issues
            )
            decisions.extend(balance_decisions)
        
        # Sort decisions by urgency and confidence
        decisions.sort(key=lambda d: (
            d.urgency == UrgencyLevel.CRITICAL,
            d.urgency == UrgencyLevel.HIGH,
            d.confidence
        ), reverse=True)
        
        return decisions[:10]  # Limit to top 10 decisions
    
    def _handle_critical_issues(
        self,
        project_issues: List[Dict[str, Any]],
        overdue_risk_members: List[Dict[str, Any]],
        ai_suggestions: Dict[str, Any]
    ) -> List[AllocationDecision]:
        """Handle critical and overdue issues"""
        decisions = []
        
        # Find critical/high priority issues
        critical_issues = [
            issue for issue in project_issues 
            if issue.get("priority") in ["Critical", "High"]
        ]
        
        # Find overdue issues
        overdue_issues = [
            issue for issue in project_issues
            if issue.get("due_date") and 
               datetime.fromisoformat(issue["due_date"]) < datetime.now()
        ]
        
        # Find issues due soon
        due_soon_cutoff = datetime.now() + timedelta(days=self.due_date_urgency_days)
        due_soon_issues = [
            issue for issue in project_issues
            if issue.get("due_date") and 
               datetime.fromisoformat(issue["due_date"]) <= due_soon_cutoff
        ]
        
        # Handle overdue issues (highest priority)
        for issue in overdue_issues:
            current_assignee = issue.get("assignee")
            
            # Check if current assignee is overloaded
            overloaded_assignee = next(
                (m for m in overdue_risk_members if m["assignee"] == current_assignee),
                None
            )
            
            if overloaded_assignee:
                decision = AllocationDecision(
                    decision_type=AllocationDecisionType.URGENT_ESCALATION,
                    confidence=0.9,
                    urgency=UrgencyLevel.CRITICAL,
                    reasoning=f"Issue {issue['key']} is overdue and assignee {current_assignee} has {overloaded_assignee['overdue_issues']} overdue issues",
                    expected_impact="Prevent further project delays and reduce assignee stress",
                    issue_key=issue["key"],
                    current_assignee=current_assignee,
                    risk_factors=["Project deadline risk", "Team morale impact"]
                )
                decisions.append(decision)
        
        # Handle critical priority issues
        for issue in critical_issues:
            if issue.get("status") not in ["Done", "Closed"]:
                current_assignee = issue.get("assignee")
                
                # Check if we can suggest better assignment
                if not current_assignee:
                    decision = AllocationDecision(
                        decision_type=AllocationDecisionType.REASSIGN,
                        confidence=0.8,
                        urgency=UrgencyLevel.HIGH,
                        reasoning=f"Critical issue {issue['key']} is unassigned and needs immediate attention",
                        expected_impact="Ensure critical issues are being actively worked on",
                        issue_key=issue["key"],
                        risk_factors=["Project timeline risk"]
                    )
                    decisions.append(decision)
        
        return decisions
    
    def _handle_overloaded_members(
        self,
        overloaded_members: List[Dict[str, Any]],
        underutilized_members: List[Dict[str, Any]],
        project_issues: List[Dict[str, Any]],
        ai_suggestions: Dict[str, Any]
    ) -> List[AllocationDecision]:
        """Handle overloaded team members"""
        decisions = []
        
        for overloaded in overloaded_members:
            assignee = overloaded["assignee"]
            overload_factor = overloaded["overload_factor"]
            
            # Find issues assigned to this person
            assignee_issues = [
                issue for issue in project_issues
                if issue.get("assignee") == assignee and 
                   issue.get("status") not in ["Done", "Closed"]
            ]
            
            if not assignee_issues:
                continue
            
            # Sort by priority and complexity for redistribution
            assignee_issues.sort(key=lambda x: (
                x.get("priority") == "Low",
                x.get("complexity", 1)
            ))
            
            # Find suitable reassignment targets
            available_members = [
                member for member in underutilized_members
                if member["capacity"] > 0
            ]
            
            if available_members:
                # Suggest redistributing lower priority issues
                redistribute_issues = [
                    issue for issue in assignee_issues
                    if issue.get("priority") in ["Low", "Medium"]
                ][:3]  # Limit redistribution
                
                for issue in redistribute_issues:
                    # Find best match based on capacity and skills
                    best_match = self._find_best_assignee_match(
                        issue, available_members, assignee_issues
                    )
                    
                    if best_match:
                        decision = AllocationDecision(
                            decision_type=AllocationDecisionType.REASSIGN,
                            confidence=0.7 + (overload_factor - 1.0) * 0.2,
                            urgency=UrgencyLevel.HIGH if overload_factor > 2.0 else UrgencyLevel.MEDIUM,
                            reasoning=f"Redistribute work from overloaded {assignee} (factor: {overload_factor:.1f}) to {best_match['assignee']}",
                            expected_impact=f"Reduce {assignee}'s workload and utilize {best_match['assignee']}'s capacity",
                            issue_key=issue["key"],
                            current_assignee=assignee,
                            suggested_assignee=best_match["assignee"],
                            workload_reduction=issue.get("story_points", 1)
                        )
                        decisions.append(decision)
            else:
                # No available team members - suggest priority adjustment
                decision = AllocationDecision(
                    decision_type=AllocationDecisionType.PRIORITY_CHANGE,
                    confidence=0.6,
                    urgency=UrgencyLevel.MEDIUM,
                    reasoning=f"{assignee} is significantly overloaded (factor: {overload_factor:.1f}) but no capacity available for redistribution",
                    expected_impact="Prioritize most important work and defer lower priority items",
                    current_assignee=assignee,
                    risk_factors=["Timeline pressure", "Quality risk due to overload"]
                )
                decisions.append(decision)
        
        return decisions
    
    def _optimize_skill_matching(
        self,
        project_issues: List[Dict[str, Any]],
        workload_analysis: Dict[str, Any],
        ai_suggestions: Dict[str, Any]
    ) -> List[AllocationDecision]:
        """Optimize skill matching for better efficiency"""
        decisions = []
        
        # Get team skills (simplified - would come from team data)
        team_skills = {}
        for workload in workload_analysis.get("individual_workloads", []):
            assignee = workload["assignee"]
            # Would normally get from HR/team database
            team_skills[assignee] = workload.get("skills", [])
        
        # Find skill mismatches
        for issue in project_issues:
            if issue.get("status") in ["Done", "Closed"]:
                continue
                
            required_skills = issue.get("required_skills", [])
            current_assignee = issue.get("assignee")
            
            if not required_skills or not current_assignee:
                continue
            
            current_skills = team_skills.get(current_assignee, [])
            
            # Calculate skill match score
            match_score = self._calculate_skill_match(required_skills, current_skills)
            
            if match_score < 0.5:  # Poor skill match
                # Find better match
                best_match = None
                best_score = match_score
                
                for member, skills in team_skills.items():
                    if member != current_assignee:
                        member_score = self._calculate_skill_match(required_skills, skills)
                        if member_score > best_score:
                            best_match = member
                            best_score = member_score
                
                if best_match and best_score > match_score + 0.2:  # Significant improvement
                    decision = AllocationDecision(
                        decision_type=AllocationDecisionType.SKILL_MATCH,
                        confidence=0.6 + (best_score - match_score),
                        urgency=UrgencyLevel.LOW,
                        reasoning=f"Better skill match for {issue['key']}: {current_assignee} ({match_score:.1f}) → {best_match} ({best_score:.1f})",
                        expected_impact="Improve development efficiency and code quality",
                        issue_key=issue["key"],
                        current_assignee=current_assignee,
                        suggested_assignee=best_match
                    )
                    decisions.append(decision)
        
        return decisions
    
    def _balance_workload_variance(
        self,
        overloaded_members: List[Dict[str, Any]],
        underutilized_members: List[Dict[str, Any]],
        project_issues: List[Dict[str, Any]]
    ) -> List[AllocationDecision]:
        """Generate decisions to balance workload variance"""
        decisions = []
        
        if not overloaded_members or not underutilized_members:
            return decisions
        
        # Simple balancing strategy
        for overloaded in overloaded_members:
            for underutilized in underutilized_members:
                if underutilized["capacity"] > 3:  # Has significant capacity
                    
                    decision = AllocationDecision(
                        decision_type=AllocationDecisionType.WORKLOAD_BALANCE,
                        confidence=0.5,
                        urgency=UrgencyLevel.LOW,
                        reasoning=f"Balance workload between {overloaded['assignee']} and {underutilized['assignee']}",
                        expected_impact="Reduce team workload variance and improve resource utilization",
                        current_assignee=overloaded["assignee"],
                        suggested_assignee=underutilized["assignee"]
                    )
                    decisions.append(decision)
                    break  # One suggestion per overloaded member
        
        return decisions
    
    def _find_best_assignee_match(
        self,
        issue: Dict[str, Any],
        available_members: List[Dict[str, Any]],
        context_issues: List[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        """Find the best available assignee for an issue"""
        
        if not available_members:
            return None
        
        issue_story_points = issue.get("story_points", 1)
        
        # Filter members with enough capacity
        suitable_members = [
            member for member in available_members
            if member["capacity"] >= issue_story_points
        ]
        
        if not suitable_members:
            return None
        
        # Simple scoring: prefer members with more capacity
        suitable_members.sort(key=lambda m: m["capacity"], reverse=True)
        
        return suitable_members[0]
    
    def _calculate_skill_match(
        self, 
        required_skills: List[str], 
        available_skills: List[str]
    ) -> float:
        """Calculate skill match score between required and available skills"""
        
        if not required_skills:
            return 1.0  # No specific skills required
        
        if not available_skills:
            return 0.0  # No skills available
        
        # Simple overlap calculation
        matches = len(set(required_skills) & set(available_skills))
        return matches / len(required_skills)
    
    def _assess_workload_severity(
        self,
        variance: float,
        overloaded_members: List[Dict[str, Any]],
        overdue_risk_members: List[Dict[str, Any]]
    ) -> str:
        """Assess overall workload distribution severity"""
        
        if overdue_risk_members:
            return "critical"
        elif len(overloaded_members) > 2 or variance > 25:
            return "high"
        elif len(overloaded_members) > 0 or variance > self.high_variance_threshold:
            return "medium"
        else:
            return "low"
    
    def evaluate_decision_outcome(
        self,
        decision: AllocationDecision,
        outcome: Dict[str, Any]
    ):
        """Evaluate the outcome of a decision for learning"""
        
        # This would be used for ML-based improvement
        # For now, just log for analysis
        logger.info(f"Decision outcome: {decision.decision_type} - {outcome}")
        
        # Store in history for future analysis
        self.decision_history.append(decision)
    
    def get_decision_statistics(self) -> Dict[str, Any]:
        """Get statistics about decision making"""
        
        if not self.decision_history:
            return {"total_decisions": 0}
        
        by_type = {}
        by_urgency = {}
        confidence_scores = []
        
        for decision in self.decision_history:
            # Count by type
            decision_type = decision.decision_type.value
            by_type[decision_type] = by_type.get(decision_type, 0) + 1
            
            # Count by urgency
            urgency = decision.urgency.value
            by_urgency[urgency] = by_urgency.get(urgency, 0) + 1
            
            # Collect confidence scores
            confidence_scores.append(decision.confidence)
        
        return {
            "total_decisions": len(self.decision_history),
            "by_type": by_type,
            "by_urgency": by_urgency,
            "avg_confidence": statistics.mean(confidence_scores),
            "confidence_distribution": {
                "min": min(confidence_scores),
                "max": max(confidence_scores),
                "median": statistics.median(confidence_scores)
            }
        }