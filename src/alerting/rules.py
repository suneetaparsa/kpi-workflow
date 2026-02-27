"""
Alert rules for KPI threshold checking.
Defines conditions for triggering alerts based on metric values and changes.
"""

from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass
from enum import Enum

from ..models import FlowMetrics, OverallMetrics, Alert, AlertSeverity, MetricType
from ..utils import generate_alert_id


class AlertCondition(str, Enum):
    """Types of alert conditions."""
    DROP_EXCEEDS = "drop_exceeds"           # Value dropped by more than threshold
    RISE_EXCEEDS = "rise_exceeds"           # Value rose by more than threshold
    BELOW_MINIMUM = "below_minimum"         # Value is below minimum threshold
    ABOVE_MAXIMUM = "above_maximum"         # Value is above maximum threshold


@dataclass
class AlertRule:
    """Definition of an alert rule."""
    name: str
    metric_type: MetricType
    condition: AlertCondition
    threshold: float
    severity: AlertSeverity
    applies_to_overall: bool = True
    applies_to_flow: bool = True
    message_template: str = ""
    recommendation: str = ""


class AlertRulesEngine:
    """
    Engine for evaluating alert rules against metrics.
    """
    
    def __init__(self, thresholds: Dict[str, Any]):
        """
        Initialize with threshold configuration.
        
        Args:
            thresholds: Threshold configuration dictionary
        """
        self.thresholds = thresholds
        self.rules = self._build_rules()
    
    def _build_rules(self) -> List[AlertRule]:
        """Build alert rules from threshold configuration."""
        rules = []
        
        overall = self.thresholds.get("overall", {})
        flow_level = self.thresholds.get("flow_level", {})
        
        # CSAT Rules
        csat_overall = overall.get("csat", {})
        csat_flow = flow_level.get("csat", {})
        
        # Critical CSAT drop (overall)
        rules.append(AlertRule(
            name="overall_csat_critical_drop",
            metric_type=MetricType.CSAT,
            condition=AlertCondition.DROP_EXCEEDS,
            threshold=csat_overall.get("critical_drop_percent", 3.0),
            severity=AlertSeverity.CRITICAL,
            applies_to_overall=True,
            applies_to_flow=False,
            message_template="Overall CSAT dropped by {change:.1f}% WoW (from {previous:.2f} to {current:.2f})",
            recommendation="Investigate recent changes to chatbot responses and escalate to product team"
        ))
        
        # Warning CSAT drop (overall)
        rules.append(AlertRule(
            name="overall_csat_warning_drop",
            metric_type=MetricType.CSAT,
            condition=AlertCondition.DROP_EXCEEDS,
            threshold=csat_overall.get("warning_drop_percent", 2.0),
            severity=AlertSeverity.WARNING,
            applies_to_overall=True,
            applies_to_flow=False,
            message_template="Overall CSAT dropped by {change:.1f}% WoW (from {previous:.2f} to {current:.2f})",
            recommendation="Monitor closely and review recent conversation logs"
        ))
        
        # Critical CSAT drop (flow-level)
        rules.append(AlertRule(
            name="flow_csat_critical_drop",
            metric_type=MetricType.CSAT,
            condition=AlertCondition.DROP_EXCEEDS,
            threshold=csat_flow.get("critical_drop_percent", 3.0),
            severity=AlertSeverity.CRITICAL,
            applies_to_overall=False,
            applies_to_flow=True,
            message_template="Flow '{flow_name}' CSAT dropped by {change:.1f}% WoW (from {previous:.2f} to {current:.2f})",
            recommendation="Review this flow's conversation design and recent changes"
        ))
        
        # CSAT minimum threshold
        rules.append(AlertRule(
            name="overall_csat_minimum",
            metric_type=MetricType.CSAT,
            condition=AlertCondition.BELOW_MINIMUM,
            threshold=csat_overall.get("minimum_threshold", 4.0),
            severity=AlertSeverity.CRITICAL,
            applies_to_overall=True,
            applies_to_flow=False,
            message_template="Overall CSAT ({current:.2f}) is below minimum threshold ({threshold:.1f})",
            recommendation="Immediate review of chatbot quality required"
        ))
        
        # Containment Rules
        containment_overall = overall.get("containment", {})
        containment_flow = flow_level.get("containment", {})
        
        rules.append(AlertRule(
            name="overall_containment_critical_drop",
            metric_type=MetricType.CONTAINMENT,
            condition=AlertCondition.DROP_EXCEEDS,
            threshold=containment_overall.get("critical_drop_percent", 5.0),
            severity=AlertSeverity.CRITICAL,
            applies_to_overall=True,
            applies_to_flow=False,
            message_template="Containment rate dropped by {change:.1f}pp WoW (from {previous:.1f}% to {current:.1f}%)",
            recommendation="Review escalation patterns and update knowledge base"
        ))
        
        rules.append(AlertRule(
            name="overall_containment_warning_drop",
            metric_type=MetricType.CONTAINMENT,
            condition=AlertCondition.DROP_EXCEEDS,
            threshold=containment_overall.get("warning_drop_percent", 3.0),
            severity=AlertSeverity.WARNING,
            applies_to_overall=True,
            applies_to_flow=False,
            message_template="Containment rate dropped by {change:.1f}pp WoW (from {previous:.1f}% to {current:.1f}%)",
            recommendation="Monitor escalation trends and common failure points"
        ))
        
        rules.append(AlertRule(
            name="flow_containment_critical_drop",
            metric_type=MetricType.CONTAINMENT,
            condition=AlertCondition.DROP_EXCEEDS,
            threshold=containment_flow.get("critical_drop_percent", 5.0),
            severity=AlertSeverity.CRITICAL,
            applies_to_overall=False,
            applies_to_flow=True,
            message_template="Flow '{flow_name}' containment dropped by {change:.1f}pp WoW",
            recommendation="Review this flow's escalation paths"
        ))
        
        # Deflection Rules
        deflection_overall = overall.get("deflection", {})
        deflection_flow = flow_level.get("deflection", {})
        
        rules.append(AlertRule(
            name="overall_deflection_critical_drop",
            metric_type=MetricType.DEFLECTION,
            condition=AlertCondition.DROP_EXCEEDS,
            threshold=deflection_overall.get("critical_drop_percent", 5.0),
            severity=AlertSeverity.CRITICAL,
            applies_to_overall=True,
            applies_to_flow=False,
            message_template="Deflection rate dropped by {change:.1f}pp WoW (from {previous:.1f}% to {current:.1f}%)",
            recommendation="Analyze agent escalation patterns and chatbot handoff points"
        ))
        
        rules.append(AlertRule(
            name="overall_deflection_warning_drop",
            metric_type=MetricType.DEFLECTION,
            condition=AlertCondition.DROP_EXCEEDS,
            threshold=deflection_overall.get("warning_drop_percent", 3.0),
            severity=AlertSeverity.WARNING,
            applies_to_overall=True,
            applies_to_flow=False,
            message_template="Deflection rate dropped by {change:.1f}pp WoW (from {previous:.1f}% to {current:.1f}%)",
            recommendation="Review deflection trends by flow"
        ))
        
        rules.append(AlertRule(
            name="flow_deflection_critical_drop",
            metric_type=MetricType.DEFLECTION,
            condition=AlertCondition.DROP_EXCEEDS,
            threshold=deflection_flow.get("critical_drop_percent", 5.0),
            severity=AlertSeverity.CRITICAL,
            applies_to_overall=False,
            applies_to_flow=True,
            message_template="Flow '{flow_name}' deflection dropped by {change:.1f}pp WoW",
            recommendation="Review this flow's self-service capabilities"
        ))
        
        # Escalation Rules (inverted - rises are bad)
        escalation_overall = overall.get("escalation", {})
        escalation_flow = flow_level.get("escalation", {})
        
        rules.append(AlertRule(
            name="overall_escalation_critical_rise",
            metric_type=MetricType.ESCALATION,
            condition=AlertCondition.RISE_EXCEEDS,
            threshold=escalation_overall.get("critical_rise_percent", 5.0),
            severity=AlertSeverity.CRITICAL,
            applies_to_overall=True,
            applies_to_flow=False,
            message_template="Escalation rate increased by {change:.1f}pp WoW (from {previous:.1f}% to {current:.1f}%)",
            recommendation="Investigate root cause of increased escalations"
        ))
        
        rules.append(AlertRule(
            name="overall_escalation_maximum",
            metric_type=MetricType.ESCALATION,
            condition=AlertCondition.ABOVE_MAXIMUM,
            threshold=escalation_overall.get("maximum_threshold", 20.0),
            severity=AlertSeverity.CRITICAL,
            applies_to_overall=True,
            applies_to_flow=False,
            message_template="Escalation rate ({current:.1f}%) exceeds maximum threshold ({threshold:.1f}%)",
            recommendation="Immediate review of escalation drivers required"
        ))
        
        return rules
    
    def get_rules_for_metric(
        self,
        metric_type: MetricType,
        is_overall: bool
    ) -> List[AlertRule]:
        """Get applicable rules for a specific metric type."""
        return [
            rule for rule in self.rules
            if rule.metric_type == metric_type
            and (
                (is_overall and rule.applies_to_overall) or
                (not is_overall and rule.applies_to_flow)
            )
        ]
    
    def format_alert_message(
        self,
        rule: AlertRule,
        current: float,
        previous: Optional[float],
        change: Optional[float],
        flow_name: Optional[str] = None
    ) -> str:
        """Format the alert message with actual values."""
        return rule.message_template.format(
            current=current,
            previous=previous or 0,
            change=abs(change) if change else 0,
            threshold=rule.threshold,
            flow_name=flow_name or "Overall"
        )
