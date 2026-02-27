"""
KPI Calculator for computing metrics, WoW changes, and aggregations.
"""

from typing import List, Dict, Any, Optional, Tuple
from datetime import date
from dataclasses import dataclass

from ..models import FlowMetrics, OverallMetrics, DataSource
from ..utils import (
    get_logger,
    calculate_percentage_point_change,
    safe_divide,
    get_week_range,
    get_previous_week_range,
)


@dataclass
class WoWComparison:
    """Container for week-over-week comparison data."""
    current_week: date
    previous_week: date
    current_value: Optional[float]
    previous_value: Optional[float]
    change: Optional[float]
    change_percent: Optional[float]


class KPICalculator:
    """
    Calculates KPIs, aggregations, and week-over-week changes.
    """
    
    def __init__(self):
        self.logger = get_logger("kpi_calculator")
    
    def calculate_wow_changes(
        self,
        current_metrics: List[FlowMetrics],
        previous_metrics: List[FlowMetrics]
    ) -> List[FlowMetrics]:
        """
        Calculate week-over-week changes for all flow metrics.
        
        Args:
            current_metrics: Current week's flow metrics
            previous_metrics: Previous week's flow metrics
        
        Returns:
            Updated current_metrics with WoW changes populated
        """
        # Create lookup for previous week metrics
        previous_lookup = {m.flow_id: m for m in previous_metrics}
        
        for metric in current_metrics:
            prev = previous_lookup.get(metric.flow_id)
            
            if prev:
                # Calculate WoW changes as percentage point differences
                metric.csat_wow_change = self._calculate_change(
                    metric.csat_score, prev.csat_score
                )
                metric.containment_wow_change = self._calculate_change(
                    metric.containment_rate, prev.containment_rate
                )
                metric.deflection_wow_change = self._calculate_change(
                    metric.deflection_rate, prev.deflection_rate
                )
                metric.escalation_wow_change = self._calculate_change(
                    metric.escalation_rate, prev.escalation_rate
                )
                metric.volume_wow_change = self._calculate_percent_change(
                    metric.total_conversations, prev.total_conversations
                )
            else:
                self.logger.debug(
                    f"No previous week data for flow: {metric.flow_id}"
                )
        
        return current_metrics
    
    def aggregate_overall_metrics(
        self,
        flow_metrics: List[FlowMetrics],
        data_sources: List[DataSource] = None
    ) -> OverallMetrics:
        """
        Aggregate flow-level metrics into overall chatbot metrics.
        
        Args:
            flow_metrics: List of flow-level metrics
            data_sources: List of data sources used
        
        Returns:
            OverallMetrics with aggregated values
        """
        if not flow_metrics:
            week_start, week_end = get_week_range()
            return OverallMetrics(
                week_start=week_start,
                week_end=week_end,
                data_sources=data_sources or []
            )
        
        # Use the first metric's week range
        week_start = flow_metrics[0].week_start
        week_end = flow_metrics[0].week_end
        
        # Calculate totals
        total_conversations = sum(m.total_conversations for m in flow_metrics)
        
        # Calculate weighted averages
        overall_csat = self._weighted_average(
            flow_metrics, "csat_score", "csat_responses"
        )
        overall_containment = self._weighted_average(
            flow_metrics, "containment_rate", "total_conversations"
        )
        overall_deflection = self._weighted_average(
            flow_metrics, "deflection_rate", "total_conversations"
        )
        overall_escalation = self._weighted_average(
            flow_metrics, "escalation_rate", "total_conversations"
        )
        
        # Identify top and underperforming flows
        top_flows, underperforming_flows = self._identify_performance_outliers(
            flow_metrics
        )
        
        # Calculate WoW changes (if available in flow metrics)
        csat_wow = self._aggregate_wow_change(flow_metrics, "csat_wow_change", "csat_responses")
        containment_wow = self._aggregate_wow_change(
            flow_metrics, "containment_wow_change", "total_conversations"
        )
        deflection_wow = self._aggregate_wow_change(
            flow_metrics, "deflection_wow_change", "total_conversations"
        )
        escalation_wow = self._aggregate_wow_change(
            flow_metrics, "escalation_wow_change", "total_conversations"
        )
        volume_wow = self._aggregate_wow_change(
            flow_metrics, "volume_wow_change", "total_conversations"
        )
        
        return OverallMetrics(
            week_start=week_start,
            week_end=week_end,
            total_conversations=total_conversations,
            overall_csat=overall_csat,
            overall_containment_rate=overall_containment,
            overall_deflection_rate=overall_deflection,
            overall_escalation_rate=overall_escalation,
            csat_wow_change=csat_wow,
            containment_wow_change=containment_wow,
            deflection_wow_change=deflection_wow,
            escalation_wow_change=escalation_wow,
            volume_wow_change=volume_wow,
            top_performing_flows=top_flows,
            underperforming_flows=underperforming_flows,
            data_sources=data_sources or []
        )
    
    def calculate_overall_wow(
        self,
        current_overall: OverallMetrics,
        previous_overall: OverallMetrics
    ) -> OverallMetrics:
        """
        Calculate WoW changes for overall metrics.
        
        Args:
            current_overall: Current week's overall metrics
            previous_overall: Previous week's overall metrics
        
        Returns:
            Updated current_overall with WoW changes
        """
        current_overall.csat_wow_change = self._calculate_change(
            current_overall.overall_csat, previous_overall.overall_csat
        )
        current_overall.containment_wow_change = self._calculate_change(
            current_overall.overall_containment_rate,
            previous_overall.overall_containment_rate
        )
        current_overall.deflection_wow_change = self._calculate_change(
            current_overall.overall_deflection_rate,
            previous_overall.overall_deflection_rate
        )
        current_overall.escalation_wow_change = self._calculate_change(
            current_overall.overall_escalation_rate,
            previous_overall.overall_escalation_rate
        )
        current_overall.volume_wow_change = self._calculate_percent_change(
            current_overall.total_conversations,
            previous_overall.total_conversations
        )
        
        return current_overall
    
    def split_flows_by_performance(
        self,
        flow_metrics: List[FlowMetrics]
    ) -> Dict[str, List[FlowMetrics]]:
        """
        Split flows into categories based on performance.
        
        Args:
            flow_metrics: List of flow metrics
        
        Returns:
            Dictionary with 'good', 'average', 'needs_attention' categories
        """
        good = []
        average = []
        needs_attention = []
        
        for metric in flow_metrics:
            score = self._calculate_performance_score(metric)
            
            if score >= 80:
                good.append(metric)
            elif score >= 60:
                average.append(metric)
            else:
                needs_attention.append(metric)
        
        return {
            "good": good,
            "average": average,
            "needs_attention": needs_attention
        }
    
    def _calculate_change(
        self,
        current: Optional[float],
        previous: Optional[float]
    ) -> Optional[float]:
        """Calculate percentage point change."""
        if current is None or previous is None:
            return None
        return calculate_percentage_point_change(current, previous)
    
    def _calculate_percent_change(
        self,
        current: float,
        previous: float
    ) -> Optional[float]:
        """Calculate percentage change."""
        if previous == 0:
            return None
        return ((current - previous) / previous) * 100
    
    def _weighted_average(
        self,
        metrics: List[FlowMetrics],
        value_attr: str,
        weight_attr: str
    ) -> Optional[float]:
        """
        Calculate weighted average for a metric.
        
        Args:
            metrics: List of FlowMetrics
            value_attr: Attribute name for the value
            weight_attr: Attribute name for the weight
        
        Returns:
            Weighted average or None if no valid data
        """
        values_weights = [
            (getattr(m, value_attr), getattr(m, weight_attr))
            for m in metrics
            if getattr(m, value_attr) is not None and getattr(m, weight_attr) > 0
        ]
        
        if not values_weights:
            return None
        
        total_weight = sum(w for _, w in values_weights)
        if total_weight == 0:
            return None
        
        weighted_sum = sum(v * w for v, w in values_weights)
        return weighted_sum / total_weight
    
    def _aggregate_wow_change(
        self,
        metrics: List[FlowMetrics],
        change_attr: str,
        weight_attr: str
    ) -> Optional[float]:
        """Aggregate WoW changes using weighted average."""
        values_weights = [
            (getattr(m, change_attr), getattr(m, weight_attr))
            for m in metrics
            if getattr(m, change_attr) is not None and getattr(m, weight_attr) > 0
        ]
        
        if not values_weights:
            return None
        
        total_weight = sum(w for _, w in values_weights)
        if total_weight == 0:
            return None
        
        weighted_sum = sum(v * w for v, w in values_weights)
        return weighted_sum / total_weight
    
    def _identify_performance_outliers(
        self,
        metrics: List[FlowMetrics]
    ) -> Tuple[List[str], List[str]]:
        """
        Identify top performing and underperforming flows.
        
        Args:
            metrics: List of flow metrics
        
        Returns:
            Tuple of (top_flows, underperforming_flows) as lists of flow names
        """
        # Score each flow
        scored_flows = []
        for metric in metrics:
            score = self._calculate_performance_score(metric)
            scored_flows.append((metric.flow_name, score))
        
        # Sort by score
        scored_flows.sort(key=lambda x: x[1], reverse=True)
        
        # Top 3 and bottom 3 (or fewer if not enough flows)
        top_count = min(3, len(scored_flows))
        bottom_count = min(3, len(scored_flows))
        
        top_flows = [name for name, _ in scored_flows[:top_count]]
        underperforming_flows = [name for name, _ in scored_flows[-bottom_count:]]
        
        # Only include underperforming if score is actually low
        underperforming_flows = [
            name for name, score in scored_flows[-bottom_count:]
            if score < 70
        ]
        
        return top_flows, underperforming_flows
    
    def _calculate_performance_score(self, metric: FlowMetrics) -> float:
        """
        Calculate a composite performance score for a flow.
        Score ranges from 0-100.
        
        Weights:
        - CSAT: 40%
        - Containment: 30%
        - Deflection: 20%
        - Escalation (inverse): 10%
        """
        score = 0.0
        weights_used = 0.0
        
        # CSAT score (normalize from 0-5 to 0-100)
        if metric.csat_score is not None:
            csat_normalized = (metric.csat_score / 5.0) * 100
            score += csat_normalized * 0.4
            weights_used += 0.4
        
        # Containment rate (already 0-100)
        if metric.containment_rate is not None:
            score += metric.containment_rate * 0.3
            weights_used += 0.3
        
        # Deflection rate (already 0-100)
        if metric.deflection_rate is not None:
            score += metric.deflection_rate * 0.2
            weights_used += 0.2
        
        # Escalation rate (inverse - lower is better)
        if metric.escalation_rate is not None:
            escalation_score = max(0, 100 - metric.escalation_rate)
            score += escalation_score * 0.1
            weights_used += 0.1
        
        # Normalize by weights actually used
        if weights_used > 0:
            score = score / weights_used
        
        return score
    
    def get_metrics_summary(
        self,
        overall: OverallMetrics,
        flow_metrics: List[FlowMetrics]
    ) -> Dict[str, Any]:
        """
        Generate a summary dictionary of all metrics.
        
        Args:
            overall: Overall metrics
            flow_metrics: List of flow metrics
        
        Returns:
            Summary dictionary for reporting
        """
        return {
            "period": {
                "week_start": overall.week_start.isoformat(),
                "week_end": overall.week_end.isoformat()
            },
            "overall": {
                "total_conversations": overall.total_conversations,
                "csat": {
                    "value": overall.overall_csat,
                    "wow_change": overall.csat_wow_change
                },
                "containment": {
                    "value": overall.overall_containment_rate,
                    "wow_change": overall.containment_wow_change
                },
                "deflection": {
                    "value": overall.overall_deflection_rate,
                    "wow_change": overall.deflection_wow_change
                },
                "escalation": {
                    "value": overall.overall_escalation_rate,
                    "wow_change": overall.escalation_wow_change
                }
            },
            "flow_count": len(flow_metrics),
            "top_flows": overall.top_performing_flows,
            "underperforming_flows": overall.underperforming_flows
        }
