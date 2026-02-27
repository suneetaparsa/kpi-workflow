"""
Main orchestrator for the Weekly KPI Workflow.
Coordinates all components to fetch, process, analyze, and report KPIs.
"""

import os
import sys
from datetime import datetime, date
from typing import List, Dict, Any, Optional
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.models import (
    DataSource,
    RawKPIData,
    FlowMetrics,
    OverallMetrics,
    Alert,
    WeeklyReport,
    AlertSeverity,
)
from src.connectors import (
    GoogleSheetsConnector,
    GmailConnector,
    GoogleDocsConnector,
    GoogleSlidesConnector,
)
from src.processors import (
    DataNormalizer,
    KPICalculator,
    DataAggregator,
)
from src.alerting import (
    AlertEngine,
    SlackNotifier,
)
from src.analytics import (
    AIAnalyzer,
    MetricsSummarizer,
)
from src.dashboard import (
    DashboardFormatter,
    SheetUpdater,
)
from src.utils import (
    get_logger,
    load_config,
    load_thresholds,
    get_week_range,
    get_previous_week_range,
    generate_report_id,
)


class KPIWorkflowOrchestrator:
    """
    Main orchestrator for the Weekly KPI Workflow.
    Coordinates all components in the pipeline.
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize the orchestrator.
        
        Args:
            config_path: Optional path to config file
        """
        self.logger = get_logger("orchestrator")
        
        # Load configurations
        self.config = load_config()
        self.thresholds = load_thresholds()
        
        # Initialize components
        self._init_connectors()
        self._init_processors()
        self._init_alerting()
        self._init_analytics()
        self._init_dashboard()
        
        self.logger.info("KPI Workflow Orchestrator initialized")
    
    def _init_connectors(self):
        """Initialize data source connectors."""
        sources_config = self.config.get("data_sources", {})
        
        self.connectors = {}
        
        if sources_config.get("google_sheets", {}).get("enabled"):
            self.connectors[DataSource.GOOGLE_SHEETS] = GoogleSheetsConnector(
                sources_config["google_sheets"]
            )
        
        if sources_config.get("gmail", {}).get("enabled"):
            self.connectors[DataSource.GMAIL] = GmailConnector(
                sources_config["gmail"]
            )
        
        if sources_config.get("google_docs", {}).get("enabled"):
            self.connectors[DataSource.GOOGLE_DOCS] = GoogleDocsConnector(
                sources_config["google_docs"]
            )
        
        if sources_config.get("google_slides", {}).get("enabled"):
            self.connectors[DataSource.GOOGLE_SLIDES] = GoogleSlidesConnector(
                sources_config["google_slides"]
            )
        
        self.logger.info(f"Initialized {len(self.connectors)} data connectors")
    
    def _init_processors(self):
        """Initialize data processors."""
        self.normalizer = DataNormalizer()
        self.calculator = KPICalculator()
        self.aggregator = DataAggregator()
    
    def _init_alerting(self):
        """Initialize alerting components."""
        self.alert_engine = AlertEngine(self.thresholds)
        
        notifications_config = self.config.get("notifications", {})
        if notifications_config.get("slack", {}).get("enabled"):
            self.slack_notifier = SlackNotifier(notifications_config["slack"])
        else:
            self.slack_notifier = None
    
    def _init_analytics(self):
        """Initialize analytics components."""
        ai_config = self.config.get("ai_analysis", {})
        
        if ai_config.get("enabled"):
            self.ai_analyzer = AIAnalyzer(ai_config)
        else:
            self.ai_analyzer = None
        
        self.summarizer = MetricsSummarizer()
    
    def _init_dashboard(self):
        """Initialize dashboard components."""
        dashboard_config = self.config.get("dashboard", {})
        
        self.formatter = DashboardFormatter()
        self.sheet_updater = SheetUpdater(dashboard_config)
    
    def run(
        self,
        week_start: Optional[date] = None,
        week_end: Optional[date] = None
    ) -> WeeklyReport:
        """
        Execute the complete KPI workflow.
        
        Args:
            week_start: Optional specific week start date
            week_end: Optional specific week end date
        
        Returns:
            WeeklyReport with all results
        """
        self.logger.info("=" * 60)
        self.logger.info("Starting Weekly KPI Workflow")
        self.logger.info("=" * 60)
        
        start_time = datetime.now()
        
        try:
            # Step 1: Fetch data from all sources
            self.logger.info("Step 1: Fetching data from sources...")
            raw_data = self._fetch_all_data()
            
            # Step 2: Normalize data
            self.logger.info("Step 2: Normalizing data...")
            current_metrics = self.normalizer.normalize(raw_data)
            
            # Step 3: Get previous week data for WoW comparison
            self.logger.info("Step 3: Fetching previous week data...")
            previous_metrics = self._get_previous_week_metrics()
            
            # Step 4: Calculate WoW changes
            self.logger.info("Step 4: Calculating WoW changes...")
            current_metrics = self.calculator.calculate_wow_changes(
                current_metrics, previous_metrics
            )
            
            # Step 5: Aggregate overall metrics
            self.logger.info("Step 5: Aggregating overall metrics...")
            data_sources = self.aggregator.get_data_sources_used(raw_data)
            overall_metrics = self.calculator.aggregate_overall_metrics(
                current_metrics, data_sources
            )
            
            # Calculate overall WoW if we have previous data
            if previous_metrics:
                previous_overall = self.calculator.aggregate_overall_metrics(
                    previous_metrics, data_sources
                )
                overall_metrics = self.calculator.calculate_overall_wow(
                    overall_metrics, previous_overall
                )
            
            # Step 6: Generate alerts
            self.logger.info("Step 6: Evaluating alert thresholds...")
            alerts = self.alert_engine.evaluate_all(overall_metrics, current_metrics)
            
            # Step 7: AI Analysis (if enabled)
            self.logger.info("Step 7: Running AI analysis...")
            ai_results = self._run_ai_analysis(
                overall_metrics, current_metrics, alerts
            )
            
            # Step 8: Format for dashboard
            self.logger.info("Step 8: Formatting dashboard data...")
            dashboard_data = self.formatter.format_for_dashboard(
                overall_metrics,
                current_metrics,
                alerts,
                ai_results.get("summary")
            )
            
            # Step 9: Update dashboard
            self.logger.info("Step 9: Updating dashboard sheets...")
            self._update_dashboard(dashboard_data)
            
            # Step 10: Send alerts
            self.logger.info("Step 10: Sending notifications...")
            self._send_notifications(alerts, overall_metrics)
            
            # Create final report
            report = self._create_report(
                overall_metrics,
                current_metrics,
                alerts,
                ai_results,
                data_sources
            )
            
            elapsed = (datetime.now() - start_time).total_seconds()
            self.logger.info("=" * 60)
            self.logger.info(f"Workflow completed in {elapsed:.2f} seconds")
            self.logger.info(f"Processed {len(current_metrics)} flows")
            self.logger.info(f"Generated {len(alerts)} alerts")
            self.logger.info("=" * 60)
            
            return report
        
        except Exception as e:
            self.logger.error(f"Workflow failed: {e}")
            raise
    
    def _fetch_all_data(self) -> List[RawKPIData]:
        """Fetch data from all enabled connectors."""
        all_data = []
        
        for source_type, connector in self.connectors.items():
            try:
                self.logger.info(f"Fetching from {source_type.value}...")
                data = connector.fetch_data()
                all_data.extend(data)
                self.logger.info(f"  Retrieved {len(data)} items")
            except Exception as e:
                self.logger.error(f"Failed to fetch from {source_type.value}: {e}")
        
        return all_data
    
    def _get_previous_week_metrics(self) -> List[FlowMetrics]:
        """
        Get previous week's metrics for WoW comparison.
        This could be from a cache, database, or re-fetching historical data.
        """
        # For now, return empty list - in production, implement historical data retrieval
        # Options:
        # 1. Store metrics in a database
        # 2. Keep a local JSON cache
        # 3. Have separate sheets for historical data
        return []
    
    def _run_ai_analysis(
        self,
        overall: OverallMetrics,
        flows: List[FlowMetrics],
        alerts: List[Alert]
    ) -> Dict[str, Any]:
        """Run AI analysis if enabled."""
        if not self.ai_analyzer:
            return {"summary": None, "recommendations": [], "insights": []}
        
        try:
            return self.ai_analyzer.analyze_kpis(overall, flows, alerts)
        except Exception as e:
            self.logger.error(f"AI analysis failed: {e}")
            return {"summary": None, "recommendations": [], "insights": []}
    
    def _update_dashboard(self, dashboard_data):
        """Update dashboard sheets."""
        try:
            sheets_data = self.formatter.format_for_sheets_export(dashboard_data)
            self.sheet_updater.update_dashboard(sheets_data)
        except Exception as e:
            self.logger.error(f"Dashboard update failed: {e}")
    
    def _send_notifications(
        self,
        alerts: List[Alert],
        overall: OverallMetrics
    ):
        """Send Slack notifications for alerts."""
        if not self.slack_notifier:
            return
        
        try:
            if alerts:
                self.slack_notifier.send_alerts(alerts)
            
            # Send weekly summary
            summary = {
                "week_start": overall.week_start.isoformat(),
                "week_end": overall.week_end.isoformat(),
                "csat": f"{overall.overall_csat:.2f}/5" if overall.overall_csat else "N/A",
                "containment": f"{overall.overall_containment_rate:.1f}%" if overall.overall_containment_rate else "N/A",
                "deflection": f"{overall.overall_deflection_rate:.1f}%" if overall.overall_deflection_rate else "N/A",
                "escalation": f"{overall.overall_escalation_rate:.1f}%" if overall.overall_escalation_rate else "N/A",
            }
            
            critical_count = sum(1 for a in alerts if a.severity == AlertSeverity.CRITICAL)
            warning_count = sum(1 for a in alerts if a.severity == AlertSeverity.WARNING)
            
            self.slack_notifier.send_weekly_report(
                summary, critical_count, warning_count
            )
        except Exception as e:
            self.logger.error(f"Notification sending failed: {e}")
    
    def _create_report(
        self,
        overall: OverallMetrics,
        flows: List[FlowMetrics],
        alerts: List[Alert],
        ai_results: Dict[str, Any],
        data_sources: List[DataSource]
    ) -> WeeklyReport:
        """Create the final weekly report."""
        return WeeklyReport(
            report_id=generate_report_id(),
            week_start=overall.week_start,
            week_end=overall.week_end,
            overall_metrics=overall,
            flow_metrics=flows,
            alerts=alerts,
            critical_alerts_count=sum(
                1 for a in alerts if a.severity == AlertSeverity.CRITICAL
            ),
            warning_alerts_count=sum(
                1 for a in alerts if a.severity == AlertSeverity.WARNING
            ),
            ai_summary=ai_results.get("summary"),
            ai_recommendations=ai_results.get("recommendations", []),
            data_sources_used=data_sources,
            data_quality_score=self.aggregator.calculate_data_quality_score(flows)
        )


def main():
    """Main entry point for the workflow."""
    print("\n" + "=" * 60)
    print("Weekly Conversational AI KPI Tracker")
    print("=" * 60 + "\n")
    
    try:
        orchestrator = KPIWorkflowOrchestrator()
        report = orchestrator.run()
        
        print("\n" + "=" * 60)
        print("REPORT SUMMARY")
        print("=" * 60)
        print(f"Report ID: {report.report_id}")
        print(f"Week: {report.week_start} to {report.week_end}")
        print(f"Flows Processed: {len(report.flow_metrics)}")
        print(f"Critical Alerts: {report.critical_alerts_count}")
        print(f"Warning Alerts: {report.warning_alerts_count}")
        print(f"Data Quality Score: {report.data_quality_score:.1f}%")
        print("=" * 60 + "\n")
        
        return report
    
    except Exception as e:
        print(f"\n❌ Error: {e}")
        raise


if __name__ == "__main__":
    main()
