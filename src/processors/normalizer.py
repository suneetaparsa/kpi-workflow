"""
Data normalizer for converting raw KPI data from different sources
into a unified format.
"""

from typing import List, Dict, Any, Optional
from datetime import date
import re

from ..models import RawKPIData, FlowMetrics, DataSource
from ..utils import get_logger, parse_date_string, get_week_range, sanitize_flow_name


class DataNormalizer:
    """
    Normalizes KPI data from different sources into a unified format.
    Each source type has specific parsing logic to handle its data structure.
    """
    
    def __init__(self):
        self.logger = get_logger("normalizer")
        
        # Column name mappings for different sources
        self.column_mappings = {
            "flow_id": ["flow_id", "flowid", "flow id", "id"],
            "flow_name": ["flow_name", "flowname", "flow name", "name", "flow", "intent"],
            "csat": ["csat", "csat_score", "customer_satisfaction", "satisfaction"],
            "csat_responses": ["csat_responses", "csat_count", "responses", "survey_count"],
            "containment": ["containment", "containment_rate", "contained", "contained_rate"],
            "deflection": ["deflection", "deflection_rate", "deflected", "deflected_rate"],
            "escalation": ["escalation", "escalation_rate", "escalated", "escalated_rate"],
            "volume": ["volume", "conversations", "total_conversations", "count", "sessions"],
            "week_start": ["week_start", "start_date", "week_starting", "period_start"],
            "week_end": ["week_end", "end_date", "week_ending", "period_end"],
            "resolution_time": ["resolution_time", "avg_resolution_time", "handle_time"],
        }
    
    def normalize(self, raw_data_list: List[RawKPIData]) -> List[FlowMetrics]:
        """
        Normalize a list of raw KPI data into FlowMetrics objects.
        
        Args:
            raw_data_list: List of RawKPIData from various sources
        
        Returns:
            List of normalized FlowMetrics objects
        """
        all_metrics = []
        
        for raw_data in raw_data_list:
            try:
                metrics = self._normalize_by_source(raw_data)
                all_metrics.extend(metrics)
            except Exception as e:
                self.logger.error(
                    f"Failed to normalize data from {raw_data.source}",
                    source_id=raw_data.source_id,
                    error=str(e)
                )
        
        # Deduplicate and merge metrics for the same flow/week
        merged_metrics = self._merge_duplicate_metrics(all_metrics)
        
        self.logger.info(
            f"Normalized {len(raw_data_list)} raw data items into {len(merged_metrics)} flow metrics"
        )
        
        return merged_metrics
    
    def _normalize_by_source(self, raw_data: RawKPIData) -> List[FlowMetrics]:
        """Route normalization based on data source type."""
        normalizers = {
            DataSource.GOOGLE_SHEETS: self._normalize_sheets_data,
            DataSource.GMAIL: self._normalize_email_data,
            DataSource.GOOGLE_DOCS: self._normalize_docs_data,
            DataSource.GOOGLE_SLIDES: self._normalize_slides_data,
        }
        
        normalizer = normalizers.get(raw_data.source)
        if normalizer:
            return normalizer(raw_data)
        
        self.logger.warning(f"No normalizer for source: {raw_data.source}")
        return []
    
    def _normalize_sheets_data(self, raw_data: RawKPIData) -> List[FlowMetrics]:
        """Normalize data from Google Sheets."""
        metrics = []
        records = raw_data.raw_data.get("records", [])
        
        for record in records:
            try:
                metric = self._parse_record_to_flow_metrics(record)
                if metric:
                    metrics.append(metric)
            except Exception as e:
                self.logger.warning(f"Failed to parse sheet record: {e}")
        
        return metrics
    
    def _normalize_email_data(self, raw_data: RawKPIData) -> List[FlowMetrics]:
        """Normalize data from email attachments."""
        metrics = []
        attachments = raw_data.raw_data.get("attachments", [])
        
        for attachment in attachments:
            records = attachment.get("data", [])
            if isinstance(records, list):
                for record in records:
                    try:
                        metric = self._parse_record_to_flow_metrics(record)
                        if metric:
                            metrics.append(metric)
                    except Exception as e:
                        self.logger.warning(f"Failed to parse email attachment record: {e}")
        
        return metrics
    
    def _normalize_docs_data(self, raw_data: RawKPIData) -> List[FlowMetrics]:
        """Normalize data from Google Docs."""
        metrics = []
        
        # Try structured data first
        structured = raw_data.raw_data.get("structured_data", {})
        if structured:
            metric = self._create_metric_from_extracted_data(structured)
            if metric:
                metrics.append(metric)
        
        # Also try to parse tables
        tables = raw_data.raw_data.get("tables", [])
        for table in tables:
            table_metrics = self._parse_table_to_metrics(table)
            metrics.extend(table_metrics)
        
        return metrics
    
    def _normalize_slides_data(self, raw_data: RawKPIData) -> List[FlowMetrics]:
        """Normalize data from Google Slides."""
        metrics = []
        
        # Try structured data extracted from slides
        structured = raw_data.raw_data.get("structured_data", {})
        if structured:
            metric = self._create_metric_from_extracted_data(structured)
            if metric:
                metrics.append(metric)
        
        # Also try to parse tables from slides
        slides = raw_data.raw_data.get("slides", [])
        for slide in slides:
            for table in slide.get("tables", []):
                table_metrics = self._parse_table_to_metrics(table)
                metrics.extend(table_metrics)
        
        return metrics
    
    def _parse_record_to_flow_metrics(
        self,
        record: Dict[str, Any]
    ) -> Optional[FlowMetrics]:
        """
        Parse a single record (row) into FlowMetrics.
        
        Args:
            record: Dictionary representing a row of data
        
        Returns:
            FlowMetrics object or None if parsing fails
        """
        # Normalize column names
        normalized_record = self._normalize_column_names(record)
        
        # Extract required fields
        flow_id = normalized_record.get("flow_id", "")
        flow_name = normalized_record.get("flow_name", "")
        
        # If no flow name, skip
        if not flow_name and not flow_id:
            return None
        
        # Generate flow_id from flow_name if not provided
        if not flow_id:
            flow_id = sanitize_flow_name(flow_name)
        
        if not flow_name:
            flow_name = flow_id
        
        # Parse dates
        week_start, week_end = self._parse_week_dates(normalized_record)
        
        # Parse metrics
        return FlowMetrics(
            flow_id=flow_id,
            flow_name=flow_name,
            week_start=week_start,
            week_end=week_end,
            total_conversations=self._parse_int(normalized_record.get("volume", 0)),
            csat_score=self._parse_float(normalized_record.get("csat")),
            csat_responses=self._parse_int(normalized_record.get("csat_responses", 0)),
            containment_rate=self._parse_percentage(normalized_record.get("containment")),
            deflection_rate=self._parse_percentage(normalized_record.get("deflection")),
            escalation_rate=self._parse_percentage(normalized_record.get("escalation")),
            avg_resolution_time_seconds=self._parse_float(
                normalized_record.get("resolution_time")
            ),
        )
    
    def _normalize_column_names(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize column names using the mapping dictionary."""
        normalized = {}
        
        for key, value in record.items():
            key_lower = key.lower().strip().replace(" ", "_")
            
            # Find the standardized column name
            matched = False
            for standard_name, aliases in self.column_mappings.items():
                if key_lower in aliases:
                    normalized[standard_name] = value
                    matched = True
                    break
            
            if not matched:
                normalized[key_lower] = value
        
        return normalized
    
    def _parse_week_dates(self, record: Dict[str, Any]) -> tuple:
        """Parse week start and end dates from a record."""
        week_start = record.get("week_start")
        week_end = record.get("week_end")
        
        # Try to parse dates
        if isinstance(week_start, str):
            week_start = parse_date_string(week_start)
        if isinstance(week_end, str):
            week_end = parse_date_string(week_end)
        
        # Default to current week if not specified
        if not week_start or not week_end:
            week_start, week_end = get_week_range()
        
        return week_start, week_end
    
    def _parse_float(self, value: Any) -> Optional[float]:
        """Safely parse a value to float."""
        if value is None:
            return None
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            # Remove common formatting
            cleaned = value.replace(",", "").replace("%", "").strip()
            try:
                return float(cleaned)
            except ValueError:
                return None
        return None
    
    def _parse_int(self, value: Any) -> int:
        """Safely parse a value to int."""
        result = self._parse_float(value)
        return int(result) if result is not None else 0
    
    def _parse_percentage(self, value: Any) -> Optional[float]:
        """Parse a percentage value (may or may not have % sign)."""
        result = self._parse_float(value)
        if result is not None:
            # If value seems to be a decimal (like 0.75), convert to percentage
            if 0 <= result <= 1:
                result = result * 100
        return result
    
    def _parse_table_to_metrics(self, table: List[List[str]]) -> List[FlowMetrics]:
        """
        Parse a table (from docs/slides) into FlowMetrics.
        Assumes first row is header.
        """
        metrics = []
        
        if len(table) < 2:
            return metrics
        
        headers = [h.lower().strip().replace(" ", "_") for h in table[0]]
        
        for row in table[1:]:
            if len(row) != len(headers):
                continue
            
            record = dict(zip(headers, row))
            metric = self._parse_record_to_flow_metrics(record)
            if metric:
                metrics.append(metric)
        
        return metrics
    
    def _create_metric_from_extracted_data(
        self,
        data: Dict[str, Any]
    ) -> Optional[FlowMetrics]:
        """Create a FlowMetrics from pattern-extracted data."""
        if not data:
            return None
        
        week_start, week_end = get_week_range()
        
        return FlowMetrics(
            flow_id="overall",
            flow_name="Overall",
            week_start=week_start,
            week_end=week_end,
            total_conversations=int(data.get("volume", 0)),
            csat_score=data.get("csat"),
            containment_rate=data.get("containment"),
            deflection_rate=data.get("deflection"),
            escalation_rate=data.get("escalation"),
            avg_resolution_time_seconds=data.get("resolution_time"),
        )
    
    def _merge_duplicate_metrics(
        self,
        metrics: List[FlowMetrics]
    ) -> List[FlowMetrics]:
        """
        Merge duplicate metrics for the same flow and week.
        Uses weighted averages for rates based on volume.
        """
        # Group by flow_id and week
        grouped: Dict[str, List[FlowMetrics]] = {}
        
        for metric in metrics:
            key = f"{metric.flow_id}_{metric.week_start}_{metric.week_end}"
            if key not in grouped:
                grouped[key] = []
            grouped[key].append(metric)
        
        merged = []
        for key, group in grouped.items():
            if len(group) == 1:
                merged.append(group[0])
            else:
                merged.append(self._merge_metrics_group(group))
        
        return merged
    
    def _merge_metrics_group(self, group: List[FlowMetrics]) -> FlowMetrics:
        """Merge a group of metrics for the same flow/week."""
        base = group[0]
        
        # Sum volumes
        total_volume = sum(m.total_conversations for m in group)
        total_csat_responses = sum(m.csat_responses for m in group)
        
        # Weighted average for rates
        def weighted_avg(attr: str) -> Optional[float]:
            values_weights = [
                (getattr(m, attr), m.total_conversations)
                for m in group
                if getattr(m, attr) is not None
            ]
            if not values_weights:
                return None
            total_weight = sum(w for _, w in values_weights)
            if total_weight == 0:
                return None
            return sum(v * w for v, w in values_weights) / total_weight
        
        return FlowMetrics(
            flow_id=base.flow_id,
            flow_name=base.flow_name,
            week_start=base.week_start,
            week_end=base.week_end,
            total_conversations=total_volume,
            csat_score=weighted_avg("csat_score"),
            csat_responses=total_csat_responses,
            containment_rate=weighted_avg("containment_rate"),
            deflection_rate=weighted_avg("deflection_rate"),
            escalation_rate=weighted_avg("escalation_rate"),
            avg_resolution_time_seconds=weighted_avg("avg_resolution_time_seconds"),
        )
