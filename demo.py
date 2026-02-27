"""
Demo script with sample data for testing the KPI workflow.
This generates synthetic data to demonstrate the system functionality.
"""

import sys
from datetime import date, datetime, timedelta
from pathlib import Path
import json
import random

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.models import (
    FlowMetrics,
    OverallMetrics,
    Alert,
    AlertSeverity,
    DataSource,
)
from src.processors import KPICalculator, DataAggregator
from src.alerting import AlertEngine
from src.analytics import MetricsSummarizer, AIAnalyzer
from src.dashboard import DashboardFormatter
from src.utils import get_week_range, get_previous_week_range, load_thresholds


def generate_sample_flows() -> list:
    """Generate sample flow names for a conversational AI system."""
    return [
        "Account Balance Inquiry",
        "Transfer Money",
        "Bill Payment",
        "Card Activation",
        "Password Reset",
        "Account Opening",
        "Loan Application",
        "Support Escalation",
        "FAQ General",
        "Branch Locator",
        "Product Information",
        "Complaint Filing",
        "Transaction History",
        "Credit Score Check",
        "Appointment Booking",
    ]


def generate_sample_metrics(
    week_start: date,
    week_end: date,
    is_current_week: bool = True
) -> list[FlowMetrics]:
    """
    Generate sample flow metrics with realistic values.
    
    Args:
        week_start: Start date of the week
        week_end: End date of the week
        is_current_week: If True, add some issues to demonstrate alerting
    
    Returns:
        List of FlowMetrics objects
    """
    flows = generate_sample_flows()
    metrics = []
    
    for i, flow_name in enumerate(flows):
        # Base values with some variation
        base_csat = random.uniform(3.8, 4.8)
        base_containment = random.uniform(65, 90)
        base_deflection = random.uniform(55, 85)
        base_escalation = random.uniform(5, 25)
        base_volume = random.randint(500, 5000)
        
        # Add some issues to current week to trigger alerts
        if is_current_week:
            # Make a couple of flows have issues
            if flow_name == "Support Escalation":
                base_csat = 3.2  # Low CSAT
                base_containment = 45  # Low containment
                base_escalation = 35  # High escalation
            elif flow_name == "Password Reset":
                base_csat = 3.5
                base_containment = 55
            elif flow_name == "Account Opening":
                base_deflection = 40  # Low deflection
        
        metrics.append(FlowMetrics(
            flow_id=flow_name.lower().replace(" ", "_"),
            flow_name=flow_name,
            week_start=week_start,
            week_end=week_end,
            total_conversations=base_volume,
            csat_score=round(base_csat, 2),
            csat_responses=int(base_volume * 0.3),  # 30% response rate
            containment_rate=round(base_containment, 1),
            deflection_rate=round(base_deflection, 1),
            escalation_rate=round(base_escalation, 1),
            avg_resolution_time_seconds=random.uniform(60, 300),
        ))
    
    return metrics


def generate_previous_week_metrics(
    current_metrics: list[FlowMetrics]
) -> list[FlowMetrics]:
    """
    Generate previous week metrics based on current week.
    Adds slight variations to simulate week-over-week changes.
    """
    prev_start, prev_end = get_previous_week_range()
    previous = []
    
    for metric in current_metrics:
        # Calculate previous values that will create specific WoW changes
        prev_csat = metric.csat_score + random.uniform(-0.5, 0.5) if metric.csat_score else None
        prev_containment = metric.containment_rate + random.uniform(-8, 8) if metric.containment_rate else None
        prev_deflection = metric.deflection_rate + random.uniform(-8, 8) if metric.deflection_rate else None
        prev_escalation = metric.escalation_rate + random.uniform(-5, 5) if metric.escalation_rate else None
        
        # Add specific changes to trigger alerts
        if metric.flow_name == "Support Escalation":
            prev_csat = 4.2  # Current is 3.2, so -1.0 drop
            prev_containment = 70  # Current is 45, so -25 drop
        elif metric.flow_name == "Password Reset":
            prev_csat = 4.3  # Current is 3.5, so -0.8 drop
        
        previous.append(FlowMetrics(
            flow_id=metric.flow_id,
            flow_name=metric.flow_name,
            week_start=prev_start,
            week_end=prev_end,
            total_conversations=int(metric.total_conversations * random.uniform(0.9, 1.1)),
            csat_score=round(max(1, min(5, prev_csat)), 2) if prev_csat else None,
            csat_responses=metric.csat_responses,
            containment_rate=round(max(0, min(100, prev_containment)), 1) if prev_containment else None,
            deflection_rate=round(max(0, min(100, prev_deflection)), 1) if prev_deflection else None,
            escalation_rate=round(max(0, min(100, prev_escalation)), 1) if prev_escalation else None,
        ))
    
    return previous


def run_demo():
    """Run the demo with sample data."""
    print("\n" + "=" * 60)
    print("KPI Workflow Demo with Sample Data")
    print("=" * 60 + "\n")
    
    # Generate sample data
    print("1. Generating sample metrics...")
    week_start, week_end = get_week_range()
    
    current_metrics = generate_sample_metrics(week_start, week_end, is_current_week=True)
    previous_metrics = generate_previous_week_metrics(current_metrics)
    
    print(f"   Generated {len(current_metrics)} flow metrics for current week")
    print(f"   Generated {len(previous_metrics)} flow metrics for previous week")
    
    # Calculate WoW changes
    print("\n2. Calculating Week-over-Week changes...")
    calculator = KPICalculator()
    current_metrics = calculator.calculate_wow_changes(current_metrics, previous_metrics)
    
    # Aggregate overall metrics
    print("\n3. Aggregating overall metrics...")
    data_sources = [DataSource.GOOGLE_SHEETS]  # Simulated
    overall_metrics = calculator.aggregate_overall_metrics(current_metrics, data_sources)
    
    # Calculate overall WoW
    previous_overall = calculator.aggregate_overall_metrics(previous_metrics, data_sources)
    overall_metrics = calculator.calculate_overall_wow(overall_metrics, previous_overall)
    
    print(f"   Overall CSAT: {overall_metrics.overall_csat:.2f}/5 (WoW: {overall_metrics.csat_wow_change:+.2f})")
    print(f"   Containment: {overall_metrics.overall_containment_rate:.1f}% (WoW: {overall_metrics.containment_wow_change:+.1f}pp)")
    print(f"   Deflection: {overall_metrics.overall_deflection_rate:.1f}% (WoW: {overall_metrics.deflection_wow_change:+.1f}pp)")
    print(f"   Escalation: {overall_metrics.overall_escalation_rate:.1f}% (WoW: {overall_metrics.escalation_wow_change:+.1f}pp)")
    
    # Generate alerts
    print("\n4. Evaluating alert thresholds...")
    thresholds = load_thresholds()
    alert_engine = AlertEngine(thresholds)
    alerts = alert_engine.evaluate_all(overall_metrics, current_metrics)
    
    critical_count = sum(1 for a in alerts if a.severity == AlertSeverity.CRITICAL)
    warning_count = sum(1 for a in alerts if a.severity == AlertSeverity.WARNING)
    
    print(f"   Generated {len(alerts)} alerts:")
    print(f"   - Critical: {critical_count}")
    print(f"   - Warning: {warning_count}")
    
    if alerts:
        print("\n   Alerts Detail:")
        for alert in alerts[:5]:  # Show first 5
            severity_icon = "🚨" if alert.severity == AlertSeverity.CRITICAL else "⚠️"
            print(f"   {severity_icon} [{alert.metric_type.value.upper()}] {alert.message}")
    
    # Generate summary
    print("\n5. Generating summaries...")
    summarizer = MetricsSummarizer()
    text_summary = summarizer.generate_text_summary(overall_metrics, current_metrics, alerts)
    
    # Format for dashboard
    print("\n6. Formatting dashboard data...")
    formatter = DashboardFormatter()
    dashboard_data = formatter.format_for_dashboard(
        overall_metrics,
        current_metrics,
        alerts,
        "AI analysis would appear here (requires OpenAI API key)"
    )
    
    # Print flow breakdown
    print("\n" + "=" * 60)
    print("FLOW-LEVEL KPI BREAKDOWN")
    print("=" * 60)
    print(f"{'Flow Name':<25} {'Volume':>8} {'CSAT':>6} {'Contain':>8} {'Deflect':>8} {'Health':<10}")
    print("-" * 75)
    
    for flow in dashboard_data.flow_breakdown[:10]:
        print(
            f"{flow['flow_name']:<25} "
            f"{flow['volume']:>8} "
            f"{flow['csat_display']:>6} "
            f"{flow['containment_display']:>8} "
            f"{flow['deflection_display']:>8} "
            f"{flow['overall_health']:<10}"
        )
    
    # Print alerts summary
    print("\n" + "=" * 60)
    print("ALERTS SUMMARY")
    print("=" * 60)
    for alert in alerts:
        severity_icon = "🚨" if alert.severity == AlertSeverity.CRITICAL else "⚠️"
        scope = f"[{alert.flow_name}]" if alert.flow_name else "[Overall]"
        print(f"{severity_icon} {scope} {alert.message}")
        if alert.recommendation:
            print(f"   💡 {alert.recommendation}")
    
    # Print text report
    print("\n" + text_summary)
    
    # Export data for inspection
    print("\n7. Exporting sample data to JSON...")
    export_data = {
        "overall_metrics": {
            "week_start": str(overall_metrics.week_start),
            "week_end": str(overall_metrics.week_end),
            "total_conversations": overall_metrics.total_conversations,
            "csat": overall_metrics.overall_csat,
            "csat_wow_change": overall_metrics.csat_wow_change,
            "containment": overall_metrics.overall_containment_rate,
            "containment_wow_change": overall_metrics.containment_wow_change,
            "deflection": overall_metrics.overall_deflection_rate,
            "deflection_wow_change": overall_metrics.deflection_wow_change,
            "escalation": overall_metrics.overall_escalation_rate,
            "escalation_wow_change": overall_metrics.escalation_wow_change,
        },
        "alerts": [
            {
                "severity": a.severity.value,
                "metric": a.metric_type.value,
                "flow": a.flow_name,
                "message": a.message,
                "recommendation": a.recommendation
            }
            for a in alerts
        ],
        "flow_count": len(current_metrics),
    }
    
    output_path = Path(__file__).parent / "sample_output.json"
    with open(output_path, "w") as f:
        json.dump(export_data, f, indent=2)
    
    print(f"   Saved to: {output_path}")
    
    print("\n" + "=" * 60)
    print("Demo Complete!")
    print("=" * 60 + "\n")
    
    return dashboard_data, alerts


if __name__ == "__main__":
    run_demo()
