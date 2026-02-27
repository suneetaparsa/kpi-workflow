"""
Google Sheets updater for dashboard output.
"""

import os
from typing import List, Dict, Any, Optional
from datetime import datetime

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
import gspread

from ..models import DashboardData
from ..utils import get_logger, get_env_variable


class SheetUpdater:
    """
    Updates Google Sheets with dashboard data.
    Manages formatting and data placement for executive dashboards.
    """
    
    SCOPES = [
        'https://www.googleapis.com/auth/spreadsheets',
        'https://www.googleapis.com/auth/drive'
    ]
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the sheet updater.
        
        Args:
            config: Dashboard configuration
        """
        self.logger = get_logger("sheet_updater")
        self.config = config or {}
        
        self._credentials = None
        self._client = None
        
        # Target spreadsheet
        self.spreadsheet_id = self.config.get(
            "output_spreadsheet_id",
            get_env_variable("DASHBOARD_SPREADSHEET_ID")
        )
        
        # Sheet names
        sheets_config = self.config.get("sheets", {})
        self.sheet_names = {
            "overall": sheets_config.get("overall_metrics", "Overall Metrics"),
            "flow_level": sheets_config.get("flow_level_kpis", "Flow-Level KPIs"),
            "trends": sheets_config.get("weekly_trends", "Weekly Trends"),
            "alerts": sheets_config.get("alerts_log", "Alerts Log"),
        }
    
    def authenticate(self) -> bool:
        """Authenticate with Google Sheets API."""
        try:
            credentials_path = get_env_variable(
                "GOOGLE_CREDENTIALS_PATH",
                "config/credentials.json"
            )
            
            if not os.path.exists(credentials_path):
                self.logger.error(f"Credentials file not found: {credentials_path}")
                return False
            
            self._credentials = Credentials.from_service_account_file(
                credentials_path,
                scopes=self.SCOPES
            )
            
            self._client = gspread.authorize(self._credentials)
            
            self.logger.info("Successfully authenticated with Google Sheets")
            return True
        
        except Exception as e:
            self.logger.error(f"Authentication failed: {e}")
            return False
    
    def update_dashboard(
        self,
        sheets_data: Dict[str, List[List[Any]]]
    ) -> bool:
        """
        Update all dashboard sheets with new data.
        
        Args:
            sheets_data: Dictionary mapping sheet names to row data
        
        Returns:
            True if successful, False otherwise
        """
        if not self._client:
            if not self.authenticate():
                return False
        
        if not self.spreadsheet_id:
            self.logger.error("No spreadsheet ID configured")
            return False
        
        try:
            spreadsheet = self._client.open_by_key(self.spreadsheet_id)
            
            for sheet_name, data in sheets_data.items():
                self._update_sheet(spreadsheet, sheet_name, data)
            
            self.logger.info(
                f"Successfully updated {len(sheets_data)} sheets in dashboard"
            )
            return True
        
        except Exception as e:
            self.logger.error(f"Failed to update dashboard: {e}")
            return False
    
    def _update_sheet(
        self,
        spreadsheet: Any,
        sheet_name: str,
        data: List[List[Any]]
    ):
        """
        Update a single sheet with data.
        
        Args:
            spreadsheet: gspread Spreadsheet object
            sheet_name: Name of the sheet to update
            data: Row data to write
        """
        try:
            # Try to get existing worksheet
            try:
                worksheet = spreadsheet.worksheet(sheet_name)
            except gspread.exceptions.WorksheetNotFound:
                # Create the worksheet if it doesn't exist
                worksheet = spreadsheet.add_worksheet(
                    title=sheet_name,
                    rows=max(100, len(data) + 10),
                    cols=20
                )
            
            # Clear existing data
            worksheet.clear()
            
            # Write new data
            if data:
                worksheet.update(
                    range_name='A1',
                    values=data
                )
            
            # Apply formatting to header row
            self._format_header(worksheet)
            
            self.logger.info(f"Updated sheet '{sheet_name}' with {len(data)} rows")
        
        except Exception as e:
            self.logger.error(f"Failed to update sheet '{sheet_name}': {e}")
            raise
    
    def _format_header(self, worksheet: Any):
        """Apply formatting to the header row."""
        try:
            # Format header row (row 1)
            worksheet.format('1:1', {
                'textFormat': {'bold': True},
                'backgroundColor': {'red': 0.2, 'green': 0.2, 'blue': 0.3}
            })
        except Exception as e:
            self.logger.warning(f"Header formatting failed: {e}")
    
    def update_overall_metrics(
        self,
        overall_data: Dict[str, Any]
    ) -> bool:
        """
        Update the overall metrics sheet.
        
        Args:
            overall_data: Overall metrics data
        
        Returns:
            True if successful
        """
        if not self._client:
            if not self.authenticate():
                return False
        
        try:
            spreadsheet = self._client.open_by_key(self.spreadsheet_id)
            worksheet = spreadsheet.worksheet(self.sheet_names["overall"])
            
            # Prepare data rows
            rows = [
                ["Metric", "Value", "WoW Change", "Status", "Last Updated"],
                ["Week Range", overall_data.get("week_range", ""), "", "", 
                 datetime.now().strftime("%Y-%m-%d %H:%M")],
                [
                    "Total Conversations",
                    overall_data.get("total_conversations", {}).get("display", ""),
                    overall_data.get("total_conversations", {}).get("change", ""),
                    "",
                    ""
                ],
                [
                    "CSAT Score",
                    overall_data.get("csat", {}).get("display", ""),
                    overall_data.get("csat", {}).get("change_display", ""),
                    overall_data.get("csat", {}).get("status", ""),
                    ""
                ],
                [
                    "Containment Rate",
                    overall_data.get("containment", {}).get("display", ""),
                    overall_data.get("containment", {}).get("change_display", ""),
                    overall_data.get("containment", {}).get("status", ""),
                    ""
                ],
                [
                    "Deflection Rate",
                    overall_data.get("deflection", {}).get("display", ""),
                    overall_data.get("deflection", {}).get("change_display", ""),
                    overall_data.get("deflection", {}).get("status", ""),
                    ""
                ],
                [
                    "Escalation Rate",
                    overall_data.get("escalation", {}).get("display", ""),
                    overall_data.get("escalation", {}).get("change_display", ""),
                    overall_data.get("escalation", {}).get("status", ""),
                    ""
                ],
                [],
                ["Top Performing Flows", ", ".join(overall_data.get("top_flows", []))],
                ["Flows Needing Attention", ", ".join(overall_data.get("attention_flows", []))],
            ]
            
            worksheet.clear()
            worksheet.update(range_name='A1', values=rows)
            self._format_header(worksheet)
            
            return True
        
        except Exception as e:
            self.logger.error(f"Failed to update overall metrics: {e}")
            return False
    
    def update_flow_metrics(
        self,
        flow_data: List[Dict[str, Any]]
    ) -> bool:
        """
        Update the flow-level KPIs sheet.
        
        Args:
            flow_data: List of flow metrics
        
        Returns:
            True if successful
        """
        if not self._client:
            if not self.authenticate():
                return False
        
        try:
            spreadsheet = self._client.open_by_key(self.spreadsheet_id)
            worksheet = spreadsheet.worksheet(self.sheet_names["flow_level"])
            
            # Header row
            rows = [[
                "Flow Name", "Volume", "Volume Δ",
                "CSAT", "CSAT Δ", "CSAT Status",
                "Containment", "Containment Δ", "Containment Status",
                "Deflection", "Deflection Δ",
                "Escalation", "Escalation Δ",
                "Overall Health"
            ]]
            
            # Data rows
            for flow in flow_data:
                rows.append([
                    flow.get("flow_name", ""),
                    flow.get("volume", 0),
                    flow.get("volume_change", ""),
                    flow.get("csat_display", ""),
                    f"{flow.get('csat_change', 0):+.2f}" if flow.get('csat_change') else "",
                    flow.get("csat_status", ""),
                    flow.get("containment_display", ""),
                    f"{flow.get('containment_change', 0):+.1f}pp" if flow.get('containment_change') else "",
                    flow.get("containment_status", ""),
                    flow.get("deflection_display", ""),
                    f"{flow.get('deflection_change', 0):+.1f}pp" if flow.get('deflection_change') else "",
                    flow.get("escalation_display", ""),
                    f"{flow.get('escalation_change', 0):+.1f}pp" if flow.get('escalation_change') else "",
                    flow.get("overall_health", "")
                ])
            
            worksheet.clear()
            worksheet.update(range_name='A1', values=rows)
            self._format_header(worksheet)
            
            # Apply conditional formatting for health status
            self._apply_conditional_formatting(worksheet, len(rows))
            
            return True
        
        except Exception as e:
            self.logger.error(f"Failed to update flow metrics: {e}")
            return False
    
    def _apply_conditional_formatting(
        self,
        worksheet: Any,
        num_rows: int
    ):
        """Apply conditional formatting for status columns."""
        try:
            # This is a simplified version - full implementation would use
            # Google Sheets API directly for conditional formatting
            pass
        except Exception as e:
            self.logger.warning(f"Conditional formatting failed: {e}")
    
    def append_to_alerts_log(
        self,
        alerts_data: List[Dict[str, Any]]
    ) -> bool:
        """
        Append new alerts to the alerts log.
        
        Args:
            alerts_data: List of alert dictionaries
        
        Returns:
            True if successful
        """
        if not self._client:
            if not self.authenticate():
                return False
        
        try:
            spreadsheet = self._client.open_by_key(self.spreadsheet_id)
            worksheet = spreadsheet.worksheet(self.sheet_names["alerts"])
            
            # Get existing data to append
            existing = worksheet.get_all_values()
            
            # If sheet is empty, add header
            if not existing:
                worksheet.update(
                    range_name='A1',
                    values=[["Timestamp", "Severity", "Metric", "Flow", "Message", "Recommendation"]]
                )
                self._format_header(worksheet)
            
            # Prepare new rows
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            new_rows = [
                [
                    timestamp,
                    alert.get("severity", ""),
                    alert.get("metric", ""),
                    alert.get("flow", ""),
                    alert.get("message", ""),
                    alert.get("recommendation", "")
                ]
                for alert in alerts_data
            ]
            
            # Append rows
            if new_rows:
                worksheet.append_rows(new_rows)
            
            return True
        
        except Exception as e:
            self.logger.error(f"Failed to append to alerts log: {e}")
            return False
