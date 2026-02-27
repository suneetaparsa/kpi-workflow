"""
Google Sheets connector for fetching KPI data.
"""

import os
from typing import List, Dict, Any, Optional
from datetime import datetime

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
import gspread

from .base import BaseConnector
from ..models import RawKPIData, DataSource
from ..utils import get_env_variable


class GoogleSheetsConnector(BaseConnector):
    """Connector for fetching KPI data from Google Sheets."""
    
    SCOPES = [
        'https://www.googleapis.com/auth/spreadsheets.readonly',
        'https://www.googleapis.com/auth/drive.readonly'
    ]
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config, DataSource.GOOGLE_SHEETS)
        self.spreadsheet_ids = config.get("spreadsheet_ids", [])
        self.sheet_names = config.get("sheet_names", [])
    
    def authenticate(self) -> bool:
        """Authenticate with Google Sheets API using service account."""
        try:
            credentials_path = get_env_variable(
                "GOOGLE_CREDENTIALS_PATH",
                "config/credentials.json"
            )
            
            if not os.path.exists(credentials_path):
                self.logger.error(
                    "Google credentials file not found",
                    path=credentials_path
                )
                return False
            
            self._credentials = Credentials.from_service_account_file(
                credentials_path,
                scopes=self.SCOPES
            )
            
            # Initialize gspread client
            self._client = gspread.authorize(self._credentials)
            
            self.logger.info("Successfully authenticated with Google Sheets API")
            return True
            
        except Exception as e:
            self.logger.error("Failed to authenticate with Google Sheets", error=str(e))
            return False
    
    def validate_connection(self) -> bool:
        """Validate connection by trying to access a spreadsheet."""
        if not self._client:
            return False
        
        try:
            if self.spreadsheet_ids:
                self._client.open_by_key(self.spreadsheet_ids[0])
            return True
        except Exception as e:
            self.logger.error("Connection validation failed", error=str(e))
            return False
    
    def fetch_data(self, **kwargs) -> List[RawKPIData]:
        """
        Fetch KPI data from configured Google Sheets.
        
        Args:
            **kwargs: Optional overrides for spreadsheet_ids and sheet_names
        
        Returns:
            List of RawKPIData objects containing sheet data
        """
        if not self._client:
            if not self.authenticate():
                return []
        
        spreadsheet_ids = kwargs.get("spreadsheet_ids", self.spreadsheet_ids)
        sheet_names = kwargs.get("sheet_names", self.sheet_names)
        
        results = []
        
        for spreadsheet_id in spreadsheet_ids:
            self.log_fetch_start(spreadsheet_id)
            
            try:
                spreadsheet = self._client.open_by_key(spreadsheet_id)
                
                # Fetch from specific sheets or all sheets
                sheets_to_fetch = sheet_names if sheet_names else [
                    ws.title for ws in spreadsheet.worksheets()
                ]
                
                for sheet_name in sheets_to_fetch:
                    try:
                        worksheet = spreadsheet.worksheet(sheet_name)
                        records = worksheet.get_all_records()
                        
                        raw_data = RawKPIData(
                            source=self.source_type,
                            source_id=f"{spreadsheet_id}/{sheet_name}",
                            extracted_at=datetime.now(),
                            raw_data={
                                "sheet_name": sheet_name,
                                "spreadsheet_title": spreadsheet.title,
                                "records": records,
                                "row_count": len(records)
                            },
                            metadata={
                                "spreadsheet_id": spreadsheet_id,
                                "sheet_name": sheet_name,
                                "last_updated": spreadsheet.lastUpdateTime
                            }
                        )
                        results.append(raw_data)
                        
                        self.log_fetch_complete(
                            f"{spreadsheet_id}/{sheet_name}",
                            len(records)
                        )
                        
                    except gspread.exceptions.WorksheetNotFound:
                        self.logger.warning(
                            f"Worksheet not found: {sheet_name}",
                            spreadsheet_id=spreadsheet_id
                        )
                        continue
                
            except Exception as e:
                self.log_fetch_error(spreadsheet_id, e)
                continue
        
        return results
    
    def fetch_sheet_as_dataframe(
        self,
        spreadsheet_id: str,
        sheet_name: str
    ) -> Optional[Any]:
        """
        Fetch a specific sheet as a pandas DataFrame.
        
        Args:
            spreadsheet_id: The spreadsheet ID
            sheet_name: The sheet name
        
        Returns:
            pandas DataFrame or None if fetch fails
        """
        import pandas as pd
        
        if not self._client:
            if not self.authenticate():
                return None
        
        try:
            spreadsheet = self._client.open_by_key(spreadsheet_id)
            worksheet = spreadsheet.worksheet(sheet_name)
            records = worksheet.get_all_records()
            return pd.DataFrame(records)
        except Exception as e:
            self.logger.error(
                "Failed to fetch sheet as DataFrame",
                spreadsheet_id=spreadsheet_id,
                sheet_name=sheet_name,
                error=str(e)
            )
            return None
    
    def get_sheet_metadata(self, spreadsheet_id: str) -> Optional[Dict[str, Any]]:
        """Get metadata about a spreadsheet."""
        if not self._client:
            if not self.authenticate():
                return None
        
        try:
            spreadsheet = self._client.open_by_key(spreadsheet_id)
            return {
                "title": spreadsheet.title,
                "id": spreadsheet.id,
                "url": spreadsheet.url,
                "last_updated": spreadsheet.lastUpdateTime,
                "sheets": [ws.title for ws in spreadsheet.worksheets()]
            }
        except Exception as e:
            self.logger.error(
                "Failed to get sheet metadata",
                spreadsheet_id=spreadsheet_id,
                error=str(e)
            )
            return None
