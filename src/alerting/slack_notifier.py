"""
Slack notification system for sending KPI alerts.
"""

import os
from typing import List, Dict, Any, Optional
from datetime import datetime
import json

import requests

from ..models import Alert, AlertSeverity, SlackMessage
from ..utils import get_logger, get_env_variable, load_thresholds


class SlackNotifier:
    """
    Sends KPI alerts and notifications to Slack channels.
    Routes alerts based on severity to appropriate channels.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the Slack notifier.
        
        Args:
            config: Notification configuration
        """
        self.logger = get_logger("slack_notifier")
        self.config = config or {}
        
        # Get webhook URL from environment
        self.webhook_url = get_env_variable("SLACK_WEBHOOK_URL")
        
        # Channel configuration
        thresholds = load_thresholds()
        routing = thresholds.get("routing", {})
        
        self.channels = {
            AlertSeverity.CRITICAL: routing.get("critical", {}).get(
                "slack_channel", "#kpi-alerts-critical"
            ),
            AlertSeverity.WARNING: routing.get("warning", {}).get(
                "slack_channel", "#kpi-alerts-warning"
            ),
            AlertSeverity.INFO: routing.get("info", {}).get(
                "slack_channel", "#kpi-updates"
            ),
        }
        
        # Mention configuration
        self.mentions = {
            AlertSeverity.CRITICAL: routing.get("critical", {}).get(
                "mention_users", ["@channel"]
            ),
            AlertSeverity.WARNING: routing.get("warning", {}).get(
                "mention_users", []
            ),
            AlertSeverity.INFO: routing.get("info", {}).get(
                "mention_users", []
            ),
        }
        
        # Colors for different severities
        self.colors = {
            AlertSeverity.CRITICAL: "#FF0000",  # Red
            AlertSeverity.WARNING: "#FFA500",   # Orange
            AlertSeverity.INFO: "#0000FF",      # Blue
        }
    
    def send_alerts(self, alerts: List[Alert]) -> Dict[str, int]:
        """
        Send all alerts to appropriate Slack channels.
        
        Args:
            alerts: List of alerts to send
        
        Returns:
            Dictionary with counts of sent alerts by severity
        """
        if not self.webhook_url:
            self.logger.warning("Slack webhook URL not configured, skipping notifications")
            return {"critical": 0, "warning": 0, "info": 0}
        
        sent_counts = {"critical": 0, "warning": 0, "info": 0}
        
        # Group alerts by severity
        alerts_by_severity: Dict[AlertSeverity, List[Alert]] = {
            AlertSeverity.CRITICAL: [],
            AlertSeverity.WARNING: [],
            AlertSeverity.INFO: [],
        }
        
        for alert in alerts:
            alerts_by_severity[alert.severity].append(alert)
        
        # Send grouped messages
        for severity, severity_alerts in alerts_by_severity.items():
            if severity_alerts:
                success = self._send_alert_group(severity, severity_alerts)
                if success:
                    sent_counts[severity.value] = len(severity_alerts)
        
        self.logger.info(
            f"Sent alerts to Slack: {sent_counts}"
        )
        
        return sent_counts
    
    def _send_alert_group(
        self,
        severity: AlertSeverity,
        alerts: List[Alert]
    ) -> bool:
        """
        Send a group of alerts with the same severity.
        
        Args:
            severity: Alert severity level
            alerts: List of alerts to send
        
        Returns:
            True if successful, False otherwise
        """
        message = self._build_alert_message(severity, alerts)
        return self._send_to_slack(message)
    
    def _build_alert_message(
        self,
        severity: AlertSeverity,
        alerts: List[Alert]
    ) -> Dict[str, Any]:
        """
        Build a Slack message for a group of alerts.
        
        Args:
            severity: Alert severity
            alerts: List of alerts
        
        Returns:
            Slack message payload
        """
        # Header based on severity
        header_emoji = {
            AlertSeverity.CRITICAL: "🚨",
            AlertSeverity.WARNING: "⚠️",
            AlertSeverity.INFO: "ℹ️",
        }
        
        header_text = f"{header_emoji[severity]} {severity.value.upper()} KPI Alerts"
        
        # Build blocks
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": header_text,
                    "emoji": True
                }
            },
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"*{len(alerts)} alert(s)* | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                    }
                ]
            },
            {"type": "divider"}
        ]
        
        # Add each alert
        for alert in alerts:
            alert_blocks = self._build_single_alert_block(alert)
            blocks.extend(alert_blocks)
        
        # Add mention if configured
        mentions = self.mentions.get(severity, [])
        text = " ".join(mentions) if mentions else header_text
        
        return {
            "channel": self.channels.get(severity, "#kpi-alerts"),
            "text": text,
            "blocks": blocks,
            "attachments": [
                {
                    "color": self.colors.get(severity, "#808080"),
                    "blocks": []
                }
            ]
        }
    
    def _build_single_alert_block(self, alert: Alert) -> List[Dict[str, Any]]:
        """Build Slack blocks for a single alert."""
        blocks = []
        
        # Title and scope
        scope = alert.flow_name if not alert.is_overall else "Overall"
        metric = alert.metric_type.value.upper()
        
        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"*{metric}* - _{scope}_"
            }
        })
        
        # Message
        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": alert.message
            }
        })
        
        # Values
        fields = []
        
        if alert.current_value is not None:
            fields.append({
                "type": "mrkdwn",
                "text": f"*Current:*\n{alert.current_value:.2f}"
            })
        
        if alert.previous_value is not None:
            fields.append({
                "type": "mrkdwn",
                "text": f"*Previous:*\n{alert.previous_value:.2f}"
            })
        
        if alert.change_percent is not None:
            change_indicator = "📉" if alert.change_percent < 0 else "📈"
            fields.append({
                "type": "mrkdwn",
                "text": f"*Change:*\n{change_indicator} {alert.change_percent:+.1f}%"
            })
        
        if fields:
            blocks.append({
                "type": "section",
                "fields": fields
            })
        
        # Recommendation
        if alert.recommendation:
            blocks.append({
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"💡 *Recommendation:* {alert.recommendation}"
                    }
                ]
            })
        
        blocks.append({"type": "divider"})
        
        return blocks
    
    def _send_to_slack(self, message: Dict[str, Any]) -> bool:
        """
        Send a message to Slack via webhook.
        
        Args:
            message: Slack message payload
        
        Returns:
            True if successful, False otherwise
        """
        try:
            response = requests.post(
                self.webhook_url,
                json=message,
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            if response.status_code == 200:
                return True
            else:
                self.logger.error(
                    f"Slack API error: {response.status_code} - {response.text}"
                )
                return False
        
        except Exception as e:
            self.logger.error(f"Failed to send Slack message: {e}")
            return False
    
    def send_summary(
        self,
        summary_text: str,
        channel: Optional[str] = None
    ) -> bool:
        """
        Send a summary message to Slack.
        
        Args:
            summary_text: Summary text to send
            channel: Target channel (defaults to info channel)
        
        Returns:
            True if successful
        """
        if not self.webhook_url:
            return False
        
        message = {
            "channel": channel or self.channels[AlertSeverity.INFO],
            "text": summary_text,
            "blocks": [
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": summary_text
                    }
                }
            ]
        }
        
        return self._send_to_slack(message)
    
    def send_weekly_report(
        self,
        overall_summary: Dict[str, Any],
        critical_count: int,
        warning_count: int
    ) -> bool:
        """
        Send a weekly KPI report summary.
        
        Args:
            overall_summary: Dictionary with overall metrics
            critical_count: Number of critical alerts
            warning_count: Number of warning alerts
        
        Returns:
            True if successful
        """
        if not self.webhook_url:
            return False
        
        # Build report blocks
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": "📊 Weekly KPI Report",
                    "emoji": True
                }
            },
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"Week: {overall_summary.get('week_start', 'N/A')} - {overall_summary.get('week_end', 'N/A')}"
                    }
                ]
            },
            {"type": "divider"},
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": "*Overall Metrics*"
                }
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*CSAT:*\n{overall_summary.get('csat', 'N/A')}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Containment:*\n{overall_summary.get('containment', 'N/A')}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Deflection:*\n{overall_summary.get('deflection', 'N/A')}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Escalation:*\n{overall_summary.get('escalation', 'N/A')}"
                    }
                ]
            },
            {"type": "divider"},
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Alerts Summary:* 🚨 {critical_count} Critical | ⚠️ {warning_count} Warning"
                }
            }
        ]
        
        message = {
            "channel": self.channels[AlertSeverity.INFO],
            "text": "Weekly KPI Report",
            "blocks": blocks
        }
        
        return self._send_to_slack(message)
