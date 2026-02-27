"""
Summarizer for generating various KPI summaries.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime

from ..models import (
    FlowMetrics, 
    OverallMetrics, 
    Alert, 
    AlertSeverity,
    WeeklyReport
)
from ..utils import get_logger, format_percentage, format_change_indicator


class MetricsSummarizer:
    """
    Generates formatted summaries of KPI data for different outputs.
    """
    
    def __init__(self):
        self.logger = get_logger("summarizer")
    
    def summarize_overall_metrics(
        self,
        metrics: OverallMetrics
    ) -> Dict[str, Any]:
        """
        Create a summary of overall metrics.
        
        Args:
            metrics: Overall metrics to summarize
        
        Returns:
            Dictionary with formatted summary
        """
        return {
            "period": {
                "week_start": metrics.week_start.isoformat(),
                "week_end": metrics.week_end.isoformat(),
                "display": f"{metrics.week_start.strftime('%b %d')} - {metrics.week_end.strftime('%b %d, %Y')}"
            },
            "volume": {
                "total_conversations": metrics.total_conversations,
                "formatted": f"{metrics.total_conversations:,}",
                "wow_change": metrics.volume_wow_change,
                "wow_indicator": format_change_indicator(metrics.volume_wow_change)
            },
            "csat": {
                "value": metrics.overall_csat,
                "formatted": f"{metrics.overall_csat:.2f}/5" if metrics.overall_csat else "N/A",
                "wow_change": metrics.csat_wow_change,
                "wow_indicator": format_change_indicator(metrics.csat_wow_change),
                "status": self._get_status(metrics.csat_wow_change, higher_is_better=True)
            },
            "containment": {
                "value": metrics.overall_containment_rate,
                "formatted": format_percentage(metrics.overall_containment_rate),
                "wow_change": metrics.containment_wow_change,
                "wow_indicator": format_change_indicator(metrics.containment_wow_change),
                "status": self._get_status(metrics.containment_wow_change, higher_is_better=True)
            },
            "deflection": {
                "value": metrics.overall_deflection_rate,
                "formatted": format_percentage(metrics.overall_deflection_rate),
                "wow_change": metrics.deflection_wow_change,
                "wow_indicator": format_change_indicator(metrics.deflection_wow_change),
                "status": self._get_status(metrics.deflection_wow_change, higher_is_better=True)
            },
            "escalation": {
                "value": metrics.overall_escalation_rate,
                "formatted": format_percentage(metrics.overall_escalation_rate),
                "wow_change": metrics.escalation_wow_change,
                "wow_indicator": format_change_indicator(metrics.escalation_wow_change),
                "status": self._get_status(metrics.escalation_wow_change, higher_is_better=False)
            },
            "top_flows": metrics.top_performing_flows,
            "underperforming_flows": metrics.underperforming_flows,
            "data_sources": [ds.value for ds in metrics.data_sources],
            "last_updated": metrics.last_updated.isoformat()
        }
    
    def summarize_flow_metrics(
        self,
        flow_metrics: List[FlowMetrics]
    ) -> List[Dict[str, Any]]:
        """
        Create summaries for all flow metrics.
        
        Args:
            flow_metrics: List of flow metrics
        
        Returns:
            List of formatted flow summaries
        """
        summaries = []
        
        for flow in flow_metrics:
            summary = {
                "flow_id": flow.flow_id,
                "flow_name": flow.flow_name,
                "volume": flow.total_conversations,
                "csat": {
                    "value": flow.csat_score,
                    "formatted": f"{flow.csat_score:.2f}" if flow.csat_score else "N/A",
                    "wow_change": flow.csat_wow_change,
                    "status": self._get_status(flow.csat_wow_change, higher_is_better=True)
                },
                "containment": {
                    "value": flow.containment_rate,
                    "formatted": format_percentage(flow.containment_rate),
                    "wow_change": flow.containment_wow_change,
                    "status": self._get_status(flow.containment_wow_change, higher_is_better=True)
                },
                "deflection": {
                    "value": flow.deflection_rate,
                    "formatted": format_percentage(flow.deflection_rate),
                    "wow_change": flow.deflection_wow_change,
                    "status": self._get_status(flow.deflection_wow_change, higher_is_better=True)
                },
                "escalation": {
                    "value": flow.escalation_rate,
                    "formatted": format_percentage(flow.escalation_rate),
                    "wow_change": flow.escalation_wow_change,
                    "status": self._get_status(flow.escalation_wow_change, higher_is_better=False)
                },
                "performance_score": self._calculate_performance_score(flow)
            }
            summaries.append(summary)
        
        # Sort by volume (highest first)
        summaries.sort(key=lambda x: x["volume"], reverse=True)
        
        return summaries
    
    def summarize_alerts(
        self,
        alerts: List[Alert]
    ) -> Dict[str, Any]:
        """
        Create a summary of alerts.
        
        Args:
            alerts: List of alerts
        
        Returns:
            Dictionary with alert summary
        """
        critical = [a for a in alerts if a.severity == AlertSeverity.CRITICAL]
        warning = [a for a in alerts if a.severity == AlertSeverity.WARNING]
        info = [a for a in alerts if a.severity == AlertSeverity.INFO]
        
        return {
            "total_count": len(alerts),
            "critical_count": len(critical),
            "warning_count": len(warning),
            "info_count": len(info),
            "requires_action": len(critical) > 0,
            "critical_alerts": [
                {
                    "title": a.title,
                    "message": a.message,
                    "metric": a.metric_type.value,
                    "flow": a.flow_name or "Overall",
                    "recommendation": a.recommendation
                }
                for a in critical
            ],
            "warning_alerts": [
                {
                    "title": a.title,
                    "message": a.message,
                    "metric": a.metric_type.value,
                    "flow": a.flow_name or "Overall"
                }
                for a in warning
            ]
        }
    
    def generate_text_summary(
        self,
        overall_metrics: OverallMetrics,
        flow_metrics: List[FlowMetrics],
        alerts: List[Alert]
    ) -> str:
        """
        Generate a plain text summary for email or reports.
        
        Args:
            overall_metrics: Overall metrics
            flow_metrics: Flow metrics
            alerts: Alerts
        
        Returns:
            Formatted text summary
        """
        lines = [
            "=" * 60,
            "WEEKLY CONVERSATIONAL AI KPI REPORT",
            f"Week: {overall_metrics.week_start} to {overall_metrics.week_end}",
            "=" * 60,
            "",
            "OVERALL METRICS",
            "-" * 30,
            f"Total Conversations: {overall_metrics.total_conversations:,}",
            f"CSAT Score: {overall_metrics.overall_csat:.2f}/5 ({format_change_indicator(overall_metrics.csat_wow_change)} WoW)",
            f"Containment Rate: {format_percentage(overall_metrics.overall_containment_rate)} ({format_change_indicator(overall_metrics.containment_wow_change)} WoW)",
            f"Deflection Rate: {format_percentage(overall_metrics.overall_deflection_rate)} ({format_change_indicator(overall_metrics.deflection_wow_change)} WoW)",
            f"Escalation Rate: {format_percentage(overall_metrics.overall_escalation_rate)} ({format_change_indicator(overall_metrics.escalation_wow_change)} WoW)",
            "",
            "TOP PERFORMING FLOWS",
            "-" * 30,
        ]
        
        for flow_name in overall_metrics.top_performing_flows[:5]:
            lines.append(f"  ✓ {flow_name}")
        
        lines.extend([
            "",
            "FLOWS NEEDING ATTENTION",
            "-" * 30,
        ])
        
        for flow_name in overall_metrics.underperforming_flows[:5]:
            lines.append(f"  ⚠ {flow_name}")
        
        # Alerts section
        critical_alerts = [a for a in alerts if a.severity == AlertSeverity.CRITICAL]
        warning_alerts = [a for a in alerts if a.severity == AlertSeverity.WARNING]
        
        lines.extend([
            "",
            "ALERTS",
            "-" * 30,
            f"Critical: {len(critical_alerts)} | Warning: {len(warning_alerts)}",
        ])
        
        for alert in critical_alerts[:5]:
            lines.append(f"  🚨 {alert.message}")
        
        lines.extend([
            "",
            "=" * 60,
            f"Report generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "=" * 60,
        ])
        
        return "\n".join(lines)
    
    def _get_status(
        self,
        change: Optional[float],
        higher_is_better: bool = True
    ) -> str:
        """Determine status based on WoW change."""
        if change is None:
            return "neutral"
        
        if higher_is_better:
            if change > 2:
                return "improving"
            elif change < -2:
                return "declining"
        else:
            if change < -2:
                return "improving"
            elif change > 2:
                return "declining"
        
        return "stable"
    
    def _calculate_performance_score(self, flow: FlowMetrics) -> float:
        """Calculate a simple performance score for a flow."""
        score = 0.0
        weights_used = 0.0
        
        if flow.csat_score is not None:
            score += (flow.csat_score / 5.0) * 40
            weights_used += 40
        
        if flow.containment_rate is not None:
            score += (flow.containment_rate / 100.0) * 30
            weights_used += 30
        
        if flow.deflection_rate is not None:
            score += (flow.deflection_rate / 100.0) * 20
            weights_used += 20
        
        if flow.escalation_rate is not None:
            score += ((100 - flow.escalation_rate) / 100.0) * 10
            weights_used += 10
        
        if weights_used > 0:
            return (score / weights_used) * 100
        
        return 0.0
