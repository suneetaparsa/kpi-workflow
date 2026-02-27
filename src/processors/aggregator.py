"""
Aggregator for merging KPI data from multiple sources.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime

from ..models import RawKPIData, FlowMetrics, DataSource
from ..utils import get_logger


class DataAggregator:
    """
    Aggregates and merges KPI data from multiple sources.
    Handles deduplication and conflict resolution.
    """
    
    def __init__(self):
        self.logger = get_logger("aggregator")
        
        # Priority order for conflicting data (higher = more trusted)
        self.source_priority = {
            DataSource.GOOGLE_SHEETS: 4,  # Primary source
            DataSource.GMAIL: 3,          # Email reports
            DataSource.GOOGLE_SLIDES: 2,  # Presentations
            DataSource.GOOGLE_DOCS: 1,    # Documents
            DataSource.MANUAL: 0,         # Manual entries
        }
    
    def merge_all_sources(
        self,
        raw_data_by_source: Dict[DataSource, List[RawKPIData]]
    ) -> List[RawKPIData]:
        """
        Merge raw data from all sources.
        
        Args:
            raw_data_by_source: Dictionary mapping data source to list of raw data
        
        Returns:
            Combined list of all raw data
        """
        all_data = []
        
        for source, data_list in raw_data_by_source.items():
            self.logger.info(
                f"Merging {len(data_list)} items from {source.value}"
            )
            all_data.extend(data_list)
        
        return all_data
    
    def merge_flow_metrics(
        self,
        metrics_by_source: Dict[DataSource, List[FlowMetrics]]
    ) -> List[FlowMetrics]:
        """
        Merge flow metrics from multiple sources with conflict resolution.
        
        Args:
            metrics_by_source: Dictionary mapping data source to flow metrics
        
        Returns:
            Merged list of flow metrics
        """
        # Group metrics by flow_id and week
        grouped: Dict[str, Dict[DataSource, FlowMetrics]] = {}
        
        for source, metrics in metrics_by_source.items():
            for metric in metrics:
                key = f"{metric.flow_id}_{metric.week_start}_{metric.week_end}"
                if key not in grouped:
                    grouped[key] = {}
                grouped[key][source] = metric
        
        # Resolve conflicts and merge
        merged = []
        for key, source_metrics in grouped.items():
            if len(source_metrics) == 1:
                # No conflict
                merged.append(list(source_metrics.values())[0])
            else:
                # Resolve conflict based on priority
                resolved = self._resolve_metric_conflict(source_metrics)
                merged.append(resolved)
        
        self.logger.info(f"Merged into {len(merged)} unique flow metrics")
        return merged
    
    def _resolve_metric_conflict(
        self,
        source_metrics: Dict[DataSource, FlowMetrics]
    ) -> FlowMetrics:
        """
        Resolve conflicts between metrics from different sources.
        Uses source priority and data completeness.
        
        Args:
            source_metrics: Dictionary mapping source to metric
        
        Returns:
            Resolved FlowMetrics
        """
        # Sort sources by priority
        sorted_sources = sorted(
            source_metrics.keys(),
            key=lambda s: self.source_priority.get(s, 0),
            reverse=True
        )
        
        # Start with highest priority source
        base_metric = source_metrics[sorted_sources[0]]
        
        # Fill in missing values from lower priority sources
        for source in sorted_sources[1:]:
            other_metric = source_metrics[source]
            base_metric = self._fill_missing_values(base_metric, other_metric)
        
        return base_metric
    
    def _fill_missing_values(
        self,
        primary: FlowMetrics,
        secondary: FlowMetrics
    ) -> FlowMetrics:
        """
        Fill missing values in primary metric from secondary.
        
        Args:
            primary: Primary metric (higher priority)
            secondary: Secondary metric (lower priority)
        
        Returns:
            Updated primary metric
        """
        # Create a copy to avoid modifying the original
        filled = FlowMetrics(
            flow_id=primary.flow_id,
            flow_name=primary.flow_name,
            week_start=primary.week_start,
            week_end=primary.week_end,
            total_conversations=primary.total_conversations or secondary.total_conversations,
            csat_score=primary.csat_score if primary.csat_score is not None else secondary.csat_score,
            csat_responses=primary.csat_responses or secondary.csat_responses,
            containment_rate=primary.containment_rate if primary.containment_rate is not None else secondary.containment_rate,
            deflection_rate=primary.deflection_rate if primary.deflection_rate is not None else secondary.deflection_rate,
            escalation_rate=primary.escalation_rate if primary.escalation_rate is not None else secondary.escalation_rate,
            avg_resolution_time_seconds=primary.avg_resolution_time_seconds if primary.avg_resolution_time_seconds is not None else secondary.avg_resolution_time_seconds,
        )
        
        return filled
    
    def aggregate_current_week_kpis(
        self,
        all_metrics: List[FlowMetrics],
        target_week_start: Any = None,
        target_week_end: Any = None
    ) -> List[FlowMetrics]:
        """
        Filter and aggregate metrics for the current/target week.
        
        Args:
            all_metrics: All available metrics
            target_week_start: Target week start date
            target_week_end: Target week end date
        
        Returns:
            Metrics for the target week only
        """
        if target_week_start is None or target_week_end is None:
            from ..utils import get_week_range
            target_week_start, target_week_end = get_week_range()
        
        current_week = [
            m for m in all_metrics
            if m.week_start == target_week_start and m.week_end == target_week_end
        ]
        
        self.logger.info(
            f"Filtered {len(current_week)} metrics for week "
            f"{target_week_start} to {target_week_end}"
        )
        
        return current_week
    
    def get_data_sources_used(
        self,
        raw_data_list: List[RawKPIData]
    ) -> List[DataSource]:
        """Get unique list of data sources used."""
        sources = set(d.source for d in raw_data_list)
        return list(sources)
    
    def calculate_data_quality_score(
        self,
        flow_metrics: List[FlowMetrics]
    ) -> float:
        """
        Calculate a data quality score based on completeness.
        
        Args:
            flow_metrics: List of flow metrics
        
        Returns:
            Score from 0-100
        """
        if not flow_metrics:
            return 0.0
        
        total_fields = 0
        filled_fields = 0
        
        for metric in flow_metrics:
            # Check each optional field
            fields_to_check = [
                metric.csat_score,
                metric.containment_rate,
                metric.deflection_rate,
                metric.escalation_rate,
            ]
            
            total_fields += len(fields_to_check)
            filled_fields += sum(1 for f in fields_to_check if f is not None)
        
        return (filled_fields / total_fields) * 100 if total_fields > 0 else 0.0
