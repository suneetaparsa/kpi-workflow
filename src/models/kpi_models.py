"""
Data models for KPI tracking system.
Defines Pydantic models for type-safe data handling.
"""

from datetime import datetime, date
from typing import Optional, List, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field, validator


class DataSource(str, Enum):
    """Enumeration of supported data sources."""
    GOOGLE_SHEETS = "google_sheets"
    GMAIL = "gmail"
    GOOGLE_DOCS = "google_docs"
    GOOGLE_SLIDES = "google_slides"
    MANUAL = "manual"


class AlertSeverity(str, Enum):
    """Alert severity levels."""
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


class MetricType(str, Enum):
    """Types of KPI metrics."""
    CSAT = "csat"
    CONTAINMENT = "containment"
    DEFLECTION = "deflection"
    ESCALATION = "escalation"
    VOLUME = "volume"
    RESOLUTION_TIME = "resolution_time"


class RawKPIData(BaseModel):
    """Raw KPI data from any source before normalization."""
    source: DataSource
    source_id: str
    extracted_at: datetime = Field(default_factory=datetime.now)
    raw_data: Dict[str, Any]
    metadata: Optional[Dict[str, Any]] = None


class FlowMetrics(BaseModel):
    """Metrics for a specific conversational flow."""
    flow_id: str
    flow_name: str
    week_start: date
    week_end: date
    
    # Core metrics
    total_conversations: int = 0
    csat_score: Optional[float] = None
    csat_responses: int = 0
    containment_rate: Optional[float] = None
    deflection_rate: Optional[float] = None
    escalation_rate: Optional[float] = None
    
    # Additional metrics
    avg_resolution_time_seconds: Optional[float] = None
    first_contact_resolution_rate: Optional[float] = None
    
    # Calculated WoW changes (populated by KPI calculator)
    csat_wow_change: Optional[float] = None
    containment_wow_change: Optional[float] = None
    deflection_wow_change: Optional[float] = None
    escalation_wow_change: Optional[float] = None
    volume_wow_change: Optional[float] = None
    
    @validator('csat_score')
    def validate_csat(cls, v):
        if v is not None and (v < 0 or v > 5):
            raise ValueError('CSAT score must be between 0 and 5')
        return v
    
    @validator('containment_rate', 'deflection_rate', 'escalation_rate')
    def validate_percentage(cls, v):
        if v is not None and (v < 0 or v > 100):
            raise ValueError('Rate must be between 0 and 100')
        return v


class OverallMetrics(BaseModel):
    """Aggregated overall chatbot metrics."""
    week_start: date
    week_end: date
    
    # Volume metrics
    total_conversations: int = 0
    unique_users: int = 0
    
    # Core metrics (weighted averages across flows)
    overall_csat: Optional[float] = None
    overall_containment_rate: Optional[float] = None
    overall_deflection_rate: Optional[float] = None
    overall_escalation_rate: Optional[float] = None
    
    # WoW changes
    csat_wow_change: Optional[float] = None
    containment_wow_change: Optional[float] = None
    deflection_wow_change: Optional[float] = None
    escalation_wow_change: Optional[float] = None
    volume_wow_change: Optional[float] = None
    
    # Additional stats
    top_performing_flows: List[str] = Field(default_factory=list)
    underperforming_flows: List[str] = Field(default_factory=list)
    
    # Metadata
    data_sources: List[DataSource] = Field(default_factory=list)
    last_updated: datetime = Field(default_factory=datetime.now)


class Alert(BaseModel):
    """Alert model for threshold violations."""
    alert_id: str
    created_at: datetime = Field(default_factory=datetime.now)
    severity: AlertSeverity
    metric_type: MetricType
    
    # Context
    flow_id: Optional[str] = None
    flow_name: Optional[str] = None
    is_overall: bool = False
    
    # Values
    current_value: float
    previous_value: Optional[float] = None
    change_percent: Optional[float] = None
    threshold_violated: float
    
    # Alert content
    title: str
    message: str
    recommendation: Optional[str] = None
    
    # Status
    acknowledged: bool = False
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime] = None


class WeeklyReport(BaseModel):
    """Complete weekly KPI report."""
    report_id: str
    generated_at: datetime = Field(default_factory=datetime.now)
    week_start: date
    week_end: date
    
    # Metrics
    overall_metrics: OverallMetrics
    flow_metrics: List[FlowMetrics] = Field(default_factory=list)
    
    # Alerts
    alerts: List[Alert] = Field(default_factory=list)
    critical_alerts_count: int = 0
    warning_alerts_count: int = 0
    
    # AI Analysis
    ai_summary: Optional[str] = None
    ai_recommendations: List[str] = Field(default_factory=list)
    
    # Data quality
    data_sources_used: List[DataSource] = Field(default_factory=list)
    data_quality_score: Optional[float] = None
    missing_data_notes: List[str] = Field(default_factory=list)


class DashboardData(BaseModel):
    """Formatted data for dashboard display."""
    overall_summary: Dict[str, Any]
    flow_breakdown: List[Dict[str, Any]]
    trend_data: List[Dict[str, Any]]
    alerts_summary: Dict[str, Any]
    ai_insights: Optional[str] = None
    last_refresh: datetime = Field(default_factory=datetime.now)


class SlackMessage(BaseModel):
    """Slack notification message model."""
    channel: str
    text: str
    blocks: Optional[List[Dict[str, Any]]] = None
    attachments: Optional[List[Dict[str, Any]]] = None
    thread_ts: Optional[str] = None
    severity: AlertSeverity = AlertSeverity.INFO
