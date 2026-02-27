"""
Dashboard data formatter for preparing data for display.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime

from ..models import (
    FlowMetrics, 
    OverallMetrics, 
    Alert, 
    AlertSeverity,
    DashboardData
)
from ..utils import get_logger, format_percentage, format_change_indicator


class DashboardFormatter:
    """
    Formats KPI data for dashboard display.
    Prepares data for Google Sheets or other dashboard outputs.
    """
    
    def __init__(self):
        self.logger = get_logger("dashboard_formatter")
    
    def format_for_dashboard(
        self,
        overall_metrics: OverallMetrics,
        flow_metrics: List[FlowMetrics],
        alerts: List[Alert],
        ai_summary: Optional[str] = None
    ) -> DashboardData:
        """
        Format all data for dashboard display.
        
        Args:
            overall_metrics: Overall chatbot metrics
            flow_metrics: Flow-level metrics
            alerts: Generated alerts
            ai_summary: AI-generated summary
        
        Returns:
            DashboardData object with formatted data
        """
        return DashboardData(
            overall_summary=self._format_overall_summary(overall_metrics),
            flow_breakdown=self._format_flow_breakdown(flow_metrics),
            trend_data=self._format_trend_data(flow_metrics),
            alerts_summary=self._format_alerts_summary(alerts),
            ai_insights=ai_summary,
            last_refresh=datetime.now()
        )
    
    def _format_overall_summary(
        self,
        metrics: OverallMetrics
    ) -> Dict[str, Any]:
        """Format overall metrics for dashboard summary section."""
        return {
            "week_range": f"{metrics.week_start.strftime('%b %d')} - {metrics.week_end.strftime('%b %d, %Y')}",
            "total_conversations": {
                "value": metrics.total_conversations,
                "display": f"{metrics.total_conversations:,}",
                "change": format_change_indicator(metrics.volume_wow_change)
            },
            "csat": {
                "value": metrics.overall_csat,
                "display": f"{metrics.overall_csat:.2f}" if metrics.overall_csat else "N/A",
                "max": 5.0,
                "change": metrics.csat_wow_change,
                "change_display": format_change_indicator(metrics.csat_wow_change),
                "status": self._get_health_status(
                    metrics.csat_wow_change, 
                    critical_threshold=-3, 
                    warning_threshold=-2
                )
            },
            "containment": {
                "value": metrics.overall_containment_rate,
                "display": format_percentage(metrics.overall_containment_rate),
                "change": metrics.containment_wow_change,
                "change_display": format_change_indicator(metrics.containment_wow_change),
                "status": self._get_health_status(
                    metrics.containment_wow_change,
                    critical_threshold=-5,
                    warning_threshold=-3
                )
            },
            "deflection": {
                "value": metrics.overall_deflection_rate,
                "display": format_percentage(metrics.overall_deflection_rate),
                "change": metrics.deflection_wow_change,
                "change_display": format_change_indicator(metrics.deflection_wow_change),
                "status": self._get_health_status(
                    metrics.deflection_wow_change,
                    critical_threshold=-5,
                    warning_threshold=-3
                )
            },
            "escalation": {
                "value": metrics.overall_escalation_rate,
                "display": format_percentage(metrics.overall_escalation_rate),
                "change": metrics.escalation_wow_change,
                "change_display": format_change_indicator(metrics.escalation_wow_change),
                "status": self._get_health_status(
                    -(metrics.escalation_wow_change or 0),  # Invert for escalation
                    critical_threshold=-5,
                    warning_threshold=-3
                )
            },
            "top_flows": metrics.top_performing_flows,
            "attention_flows": metrics.underperforming_flows
        }
    
    def _format_flow_breakdown(
        self,
        flow_metrics: List[FlowMetrics]
    ) -> List[Dict[str, Any]]:
        """Format flow-level metrics for breakdown table."""
        formatted = []
        
        for flow in flow_metrics:
            formatted.append({
                "flow_name": flow.flow_name,
                "flow_id": flow.flow_id,
                "volume": flow.total_conversations,
                "volume_display": f"{flow.total_conversations:,}",
                "volume_change": format_change_indicator(flow.volume_wow_change),
                
                "csat_value": flow.csat_score,
                "csat_display": f"{flow.csat_score:.2f}" if flow.csat_score else "-",
                "csat_change": flow.csat_wow_change,
                "csat_status": self._get_health_status(flow.csat_wow_change, -3, -2),
                
                "containment_value": flow.containment_rate,
                "containment_display": format_percentage(flow.containment_rate),
                "containment_change": flow.containment_wow_change,
                "containment_status": self._get_health_status(flow.containment_wow_change, -5, -3),
                
                "deflection_value": flow.deflection_rate,
                "deflection_display": format_percentage(flow.deflection_rate),
                "deflection_change": flow.deflection_wow_change,
                "deflection_status": self._get_health_status(flow.deflection_wow_change, -5, -3),
                
                "escalation_value": flow.escalation_rate,
                "escalation_display": format_percentage(flow.escalation_rate),
                "escalation_change": flow.escalation_wow_change,
                "escalation_status": self._get_health_status(
                    -(flow.escalation_wow_change or 0), -5, -3
                ),
                
                "overall_health": self._calculate_flow_health(flow)
            })
        
        # Sort by volume (highest first)
        formatted.sort(key=lambda x: x["volume"], reverse=True)
        
        return formatted
    
    def _format_trend_data(
        self,
        flow_metrics: List[FlowMetrics]
    ) -> List[Dict[str, Any]]:
        """Format data for trend visualization."""
        # Group metrics by week for trend analysis
        # For now, return current week data
        trend_data = []
        
        for flow in flow_metrics:
            trend_data.append({
                "week": flow.week_start.isoformat(),
                "flow_name": flow.flow_name,
                "csat": flow.csat_score,
                "containment": flow.containment_rate,
                "deflection": flow.deflection_rate,
                "escalation": flow.escalation_rate,
                "volume": flow.total_conversations
            })
        
        return trend_data
    
    def _format_alerts_summary(
        self,
        alerts: List[Alert]
    ) -> Dict[str, Any]:
        """Format alerts for dashboard display."""
        critical = [a for a in alerts if a.severity == AlertSeverity.CRITICAL]
        warning = [a for a in alerts if a.severity == AlertSeverity.WARNING]
        
        return {
            "total": len(alerts),
            "critical_count": len(critical),
            "warning_count": len(warning),
            "has_critical": len(critical) > 0,
            "alerts": [
                {
                    "severity": a.severity.value,
                    "title": a.title,
                    "message": a.message,
                    "metric": a.metric_type.value,
                    "flow": a.flow_name or "Overall",
                    "is_overall": a.is_overall,
                    "current_value": a.current_value,
                    "change": a.change_percent,
                    "recommendation": a.recommendation
                }
                for a in alerts
            ]
        }
    
    def _get_health_status(
        self,
        change: Optional[float],
        critical_threshold: float,
        warning_threshold: float
    ) -> str:
        """
        Determine health status based on change value.
        
        Args:
            change: The WoW change value
            critical_threshold: Threshold for critical status
            warning_threshold: Threshold for warning status
        
        Returns:
            Status string: 'good', 'warning', 'critical', or 'neutral'
        """
        if change is None:
            return "neutral"
        
        if change <= critical_threshold:
            return "critical"
        elif change <= warning_threshold:
            return "warning"
        elif change >= 2:
            return "good"
        else:
            return "neutral"
    
    def _calculate_flow_health(self, flow: FlowMetrics) -> str:
        """Calculate overall health status for a flow."""
        # Check for critical conditions
        if flow.csat_wow_change and flow.csat_wow_change < -3:
            return "critical"
        if flow.containment_wow_change and flow.containment_wow_change < -5:
            return "critical"
        if flow.csat_score and flow.csat_score < 3.5:
            return "critical"
        
        # Check for warning conditions
        if flow.csat_wow_change and flow.csat_wow_change < -2:
            return "warning"
        if flow.containment_wow_change and flow.containment_wow_change < -3:
            return "warning"
        
        # Check for good conditions
        if flow.csat_score and flow.csat_score >= 4.5:
            if flow.containment_rate and flow.containment_rate >= 80:
                return "excellent"
        
        return "good"
    
    def format_for_sheets_export(
        self,
        dashboard_data: DashboardData
    ) -> Dict[str, List[List[Any]]]:
        """
        Format dashboard data for Google Sheets export.
        
        Args:
            dashboard_data: Formatted dashboard data
        
        Returns:
            Dictionary with sheet names and row data
        """
        sheets = {}
        
        # Overall Metrics Sheet
        overall = dashboard_data.overall_summary
        sheets["Overall Metrics"] = [
            ["Metric", "Value", "WoW Change", "Status"],
            ["Week", overall.get("week_range", ""), "", ""],
            ["Total Conversations", overall.get("total_conversations", {}).get("display", ""), 
             overall.get("total_conversations", {}).get("change", ""), ""],
            ["CSAT", overall.get("csat", {}).get("display", ""),
             overall.get("csat", {}).get("change_display", ""),
             overall.get("csat", {}).get("status", "")],
            ["Containment Rate", overall.get("containment", {}).get("display", ""),
             overall.get("containment", {}).get("change_display", ""),
             overall.get("containment", {}).get("status", "")],
            ["Deflection Rate", overall.get("deflection", {}).get("display", ""),
             overall.get("deflection", {}).get("change_display", ""),
             overall.get("deflection", {}).get("status", "")],
            ["Escalation Rate", overall.get("escalation", {}).get("display", ""),
             overall.get("escalation", {}).get("change_display", ""),
             overall.get("escalation", {}).get("status", "")],
        ]
        
        # Flow Breakdown Sheet
        flow_rows = [
            ["Flow Name", "Volume", "CSAT", "CSAT Change", 
             "Containment", "Containment Change",
             "Deflection", "Deflection Change",
             "Escalation", "Escalation Change", "Health"]
        ]
        
        for flow in dashboard_data.flow_breakdown:
            flow_rows.append([
                flow.get("flow_name", ""),
                flow.get("volume", 0),
                flow.get("csat_display", ""),
                flow.get("csat_change", ""),
                flow.get("containment_display", ""),
                flow.get("containment_change", ""),
                flow.get("deflection_display", ""),
                flow.get("deflection_change", ""),
                flow.get("escalation_display", ""),
                flow.get("escalation_change", ""),
                flow.get("overall_health", "")
            ])
        
        sheets["Flow-Level KPIs"] = flow_rows
        
        # Alerts Sheet
        alerts_summary = dashboard_data.alerts_summary
        alerts_rows = [
            ["Severity", "Metric", "Flow", "Message", "Recommendation"]
        ]
        
        for alert in alerts_summary.get("alerts", []):
            alerts_rows.append([
                alert.get("severity", ""),
                alert.get("metric", ""),
                alert.get("flow", ""),
                alert.get("message", ""),
                alert.get("recommendation", "")
            ])
        
        sheets["Alerts Log"] = alerts_rows
        
        return sheets
