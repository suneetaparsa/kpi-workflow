"""
Alert Engine for evaluating metrics against thresholds and generating alerts.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime

from ..models import (
    FlowMetrics, 
    OverallMetrics, 
    Alert, 
    AlertSeverity, 
    MetricType
)
from ..utils import get_logger, load_thresholds, generate_alert_id
from .rules import AlertRulesEngine, AlertRule, AlertCondition


class AlertEngine:
    """
    Evaluates KPI metrics against configured thresholds and generates alerts.
    Supports both overall and flow-level alerting with configurable severity.
    """
    
    def __init__(self, thresholds: Optional[Dict[str, Any]] = None):
        """
        Initialize the alert engine.
        
        Args:
            thresholds: Threshold configuration (loads from file if not provided)
        """
        self.logger = get_logger("alert_engine")
        self.thresholds = thresholds or load_thresholds()
        self.rules_engine = AlertRulesEngine(self.thresholds)
        
        # Minimum volume to trigger alerts
        volume_config = self.thresholds.get("volume", {})
        self.min_conversations = volume_config.get("minimum_conversations", 100)
        
        # Alert suppression settings
        suppression = self.thresholds.get("suppression", {})
        self.max_alerts_per_run = suppression.get("max_alerts_per_run", 10)
    
    def evaluate_all(
        self,
        overall_metrics: OverallMetrics,
        flow_metrics: List[FlowMetrics]
    ) -> List[Alert]:
        """
        Evaluate all metrics and generate alerts.
        
        Args:
            overall_metrics: Aggregated overall metrics
            flow_metrics: List of flow-level metrics
        
        Returns:
            List of generated alerts
        """
        alerts = []
        
        # Evaluate overall metrics
        overall_alerts = self.evaluate_overall_metrics(overall_metrics)
        alerts.extend(overall_alerts)
        
        # Evaluate flow-level metrics
        for flow_metric in flow_metrics:
            # Skip flows with insufficient volume
            if flow_metric.total_conversations < self.min_conversations:
                continue
            
            flow_alerts = self.evaluate_flow_metrics(flow_metric)
            alerts.extend(flow_alerts)
        
        # Sort by severity and limit
        alerts = self._prioritize_and_limit_alerts(alerts)
        
        self.logger.info(
            f"Generated {len(alerts)} alerts "
            f"(Critical: {sum(1 for a in alerts if a.severity == AlertSeverity.CRITICAL)}, "
            f"Warning: {sum(1 for a in alerts if a.severity == AlertSeverity.WARNING)})"
        )
        
        return alerts
    
    def evaluate_overall_metrics(
        self,
        metrics: OverallMetrics
    ) -> List[Alert]:
        """
        Evaluate overall metrics and generate alerts.
        
        Args:
            metrics: Overall metrics to evaluate
        
        Returns:
            List of alerts for overall metrics
        """
        alerts = []
        
        # Check CSAT
        csat_alerts = self._check_metric(
            metric_type=MetricType.CSAT,
            current_value=metrics.overall_csat,
            wow_change=metrics.csat_wow_change,
            is_overall=True
        )
        alerts.extend(csat_alerts)
        
        # Check Containment
        containment_alerts = self._check_metric(
            metric_type=MetricType.CONTAINMENT,
            current_value=metrics.overall_containment_rate,
            wow_change=metrics.containment_wow_change,
            is_overall=True
        )
        alerts.extend(containment_alerts)
        
        # Check Deflection
        deflection_alerts = self._check_metric(
            metric_type=MetricType.DEFLECTION,
            current_value=metrics.overall_deflection_rate,
            wow_change=metrics.deflection_wow_change,
            is_overall=True
        )
        alerts.extend(deflection_alerts)
        
        # Check Escalation
        escalation_alerts = self._check_metric(
            metric_type=MetricType.ESCALATION,
            current_value=metrics.overall_escalation_rate,
            wow_change=metrics.escalation_wow_change,
            is_overall=True
        )
        alerts.extend(escalation_alerts)
        
        return alerts
    
    def evaluate_flow_metrics(
        self,
        metrics: FlowMetrics
    ) -> List[Alert]:
        """
        Evaluate flow-level metrics and generate alerts.
        
        Args:
            metrics: Flow metrics to evaluate
        
        Returns:
            List of alerts for the flow
        """
        alerts = []
        
        # Check CSAT
        csat_alerts = self._check_metric(
            metric_type=MetricType.CSAT,
            current_value=metrics.csat_score,
            wow_change=metrics.csat_wow_change,
            is_overall=False,
            flow_id=metrics.flow_id,
            flow_name=metrics.flow_name
        )
        alerts.extend(csat_alerts)
        
        # Check Containment
        containment_alerts = self._check_metric(
            metric_type=MetricType.CONTAINMENT,
            current_value=metrics.containment_rate,
            wow_change=metrics.containment_wow_change,
            is_overall=False,
            flow_id=metrics.flow_id,
            flow_name=metrics.flow_name
        )
        alerts.extend(containment_alerts)
        
        # Check Deflection
        deflection_alerts = self._check_metric(
            metric_type=MetricType.DEFLECTION,
            current_value=metrics.deflection_rate,
            wow_change=metrics.deflection_wow_change,
            is_overall=False,
            flow_id=metrics.flow_id,
            flow_name=metrics.flow_name
        )
        alerts.extend(deflection_alerts)
        
        # Check Escalation
        escalation_alerts = self._check_metric(
            metric_type=MetricType.ESCALATION,
            current_value=metrics.escalation_rate,
            wow_change=metrics.escalation_wow_change,
            is_overall=False,
            flow_id=metrics.flow_id,
            flow_name=metrics.flow_name
        )
        alerts.extend(escalation_alerts)
        
        return alerts
    
    def _check_metric(
        self,
        metric_type: MetricType,
        current_value: Optional[float],
        wow_change: Optional[float],
        is_overall: bool,
        flow_id: Optional[str] = None,
        flow_name: Optional[str] = None
    ) -> List[Alert]:
        """
        Check a specific metric against applicable rules.
        
        Args:
            metric_type: Type of metric
            current_value: Current value of the metric
            wow_change: Week-over-week change
            is_overall: Whether this is an overall metric
            flow_id: Flow ID (for flow-level metrics)
            flow_name: Flow name (for flow-level metrics)
        
        Returns:
            List of triggered alerts
        """
        if current_value is None:
            return []
        
        alerts = []
        rules = self.rules_engine.get_rules_for_metric(metric_type, is_overall)
        
        # Track which severity we've already alerted on to avoid duplicates
        alerted_severities = set()
        
        for rule in rules:
            # Skip if we already have an alert of this severity or higher
            if any(
                s.value <= rule.severity.value 
                for s in alerted_severities
            ):
                continue
            
            triggered = self._evaluate_rule(
                rule, current_value, wow_change
            )
            
            if triggered:
                # Calculate previous value for message
                previous_value = None
                if wow_change is not None:
                    previous_value = current_value - wow_change
                
                alert = self._create_alert(
                    rule=rule,
                    current_value=current_value,
                    previous_value=previous_value,
                    change=wow_change,
                    is_overall=is_overall,
                    flow_id=flow_id,
                    flow_name=flow_name
                )
                alerts.append(alert)
                alerted_severities.add(rule.severity)
        
        return alerts
    
    def _evaluate_rule(
        self,
        rule: AlertRule,
        current_value: float,
        wow_change: Optional[float]
    ) -> bool:
        """
        Evaluate if a rule is triggered.
        
        Args:
            rule: The rule to evaluate
            current_value: Current metric value
            wow_change: Week-over-week change
        
        Returns:
            True if the rule is triggered
        """
        if rule.condition == AlertCondition.DROP_EXCEEDS:
            # Check if WoW change is a drop exceeding threshold
            if wow_change is not None and wow_change < 0:
                return abs(wow_change) > rule.threshold
        
        elif rule.condition == AlertCondition.RISE_EXCEEDS:
            # Check if WoW change is a rise exceeding threshold
            if wow_change is not None and wow_change > 0:
                return wow_change > rule.threshold
        
        elif rule.condition == AlertCondition.BELOW_MINIMUM:
            # Check if current value is below minimum
            return current_value < rule.threshold
        
        elif rule.condition == AlertCondition.ABOVE_MAXIMUM:
            # Check if current value is above maximum
            return current_value > rule.threshold
        
        return False
    
    def _create_alert(
        self,
        rule: AlertRule,
        current_value: float,
        previous_value: Optional[float],
        change: Optional[float],
        is_overall: bool,
        flow_id: Optional[str],
        flow_name: Optional[str]
    ) -> Alert:
        """Create an Alert object from a triggered rule."""
        message = self.rules_engine.format_alert_message(
            rule=rule,
            current=current_value,
            previous=previous_value,
            change=change,
            flow_name=flow_name
        )
        
        title = f"{'Overall' if is_overall else flow_name} {rule.metric_type.value.upper()} Alert"
        
        return Alert(
            alert_id=generate_alert_id(),
            severity=rule.severity,
            metric_type=rule.metric_type,
            flow_id=flow_id,
            flow_name=flow_name,
            is_overall=is_overall,
            current_value=current_value,
            previous_value=previous_value,
            change_percent=change,
            threshold_violated=rule.threshold,
            title=title,
            message=message,
            recommendation=rule.recommendation
        )
    
    def _prioritize_and_limit_alerts(
        self,
        alerts: List[Alert]
    ) -> List[Alert]:
        """
        Prioritize alerts by severity and limit the count.
        
        Args:
            alerts: List of all generated alerts
        
        Returns:
            Prioritized and limited list of alerts
        """
        # Sort by severity (critical first) and then by is_overall (overall first)
        severity_order = {
            AlertSeverity.CRITICAL: 0,
            AlertSeverity.WARNING: 1,
            AlertSeverity.INFO: 2
        }
        
        sorted_alerts = sorted(
            alerts,
            key=lambda a: (severity_order[a.severity], not a.is_overall)
        )
        
        # Limit to max alerts
        return sorted_alerts[:self.max_alerts_per_run]
    
    def check_csat_threshold(
        self,
        current_csat: float,
        previous_csat: float,
        threshold_percent: float = 3.0
    ) -> Optional[Alert]:
        """
        Quick check for CSAT threshold violation.
        Convenience method for simple CSAT checks.
        
        Args:
            current_csat: Current CSAT score
            previous_csat: Previous CSAT score
            threshold_percent: Drop threshold percentage
        
        Returns:
            Alert if threshold violated, None otherwise
        """
        change = current_csat - previous_csat
        
        if change < 0 and abs(change) > threshold_percent:
            return Alert(
                alert_id=generate_alert_id(),
                severity=AlertSeverity.CRITICAL,
                metric_type=MetricType.CSAT,
                is_overall=True,
                current_value=current_csat,
                previous_value=previous_csat,
                change_percent=change,
                threshold_violated=threshold_percent,
                title="CSAT Critical Drop",
                message=f"CSAT dropped by {abs(change):.1f}% (from {previous_csat:.2f} to {current_csat:.2f})",
                recommendation="Immediate investigation required"
            )
        
        return None
