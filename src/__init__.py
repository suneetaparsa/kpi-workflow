"""
Source package initialization.
"""

from .models import (
    DataSource,
    AlertSeverity,
    MetricType,
    RawKPIData,
    FlowMetrics,
    OverallMetrics,
    Alert,
    WeeklyReport,
    DashboardData,
    SlackMessage,
)

from .connectors import (
    BaseConnector,
    GoogleSheetsConnector,
    GmailConnector,
    GoogleDocsConnector,
    GoogleSlidesConnector,
)

from .processors import (
    DataNormalizer,
    KPICalculator,
    DataAggregator,
)

from .alerting import (
    AlertEngine,
    AlertRulesEngine,
    SlackNotifier,
)

from .analytics import (
    AIAnalyzer,
    MetricsSummarizer,
)

from .dashboard import (
    DashboardFormatter,
    SheetUpdater,
)

from .utils import (
    get_logger,
    load_config,
    load_thresholds,
)

__all__ = [
    # Models
    "DataSource",
    "AlertSeverity",
    "MetricType",
    "RawKPIData",
    "FlowMetrics",
    "OverallMetrics",
    "Alert",
    "WeeklyReport",
    "DashboardData",
    "SlackMessage",
    
    # Connectors
    "BaseConnector",
    "GoogleSheetsConnector",
    "GmailConnector",
    "GoogleDocsConnector",
    "GoogleSlidesConnector",
    
    # Processors
    "DataNormalizer",
    "KPICalculator",
    "DataAggregator",
    
    # Alerting
    "AlertEngine",
    "AlertRulesEngine",
    "SlackNotifier",
    
    # Analytics
    "AIAnalyzer",
    "MetricsSummarizer",
    
    # Dashboard
    "DashboardFormatter",
    "SheetUpdater",
    
    # Utils
    "get_logger",
    "load_config",
    "load_thresholds",
]
