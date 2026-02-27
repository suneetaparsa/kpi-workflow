"""
Google Slides connector for fetching KPI data from presentations.
"""

import os
import re
from typing import List, Dict, Any, Optional
from datetime import datetime

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

from .base import BaseConnector
from ..models import RawKPIData, DataSource
from ..utils import get_env_variable


class GoogleSlidesConnector(BaseConnector):
    """Connector for fetching KPI data from Google Slides presentations."""
    
    SCOPES = [
        'https://www.googleapis.com/auth/presentations.readonly',
        'https://www.googleapis.com/auth/drive.readonly'
    ]
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config, DataSource.GOOGLE_SLIDES)
        self.presentation_ids = config.get("presentation_ids", [])
    
    def authenticate(self) -> bool:
        """Authenticate with Google Slides API using service account."""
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
            
            self._client = build('slides', 'v1', credentials=self._credentials)
            
            self.logger.info("Successfully authenticated with Google Slides API")
            return True
            
        except Exception as e:
            self.logger.error("Failed to authenticate with Google Slides", error=str(e))
            return False
    
    def validate_connection(self) -> bool:
        """Validate connection by trying to access a presentation."""
        if not self._client:
            return False
        
        try:
            if self.presentation_ids:
                self._client.presentations().get(
                    presentationId=self.presentation_ids[0]
                ).execute()
            return True
        except Exception as e:
            self.logger.error("Connection validation failed", error=str(e))
            return False
    
    def fetch_data(self, **kwargs) -> List[RawKPIData]:
        """
        Fetch KPI data from configured Google Slides presentations.
        
        Args:
            **kwargs: Optional overrides for presentation_ids
        
        Returns:
            List of RawKPIData objects containing presentation data
        """
        if not self._client:
            if not self.authenticate():
                return []
        
        presentation_ids = kwargs.get("presentation_ids", self.presentation_ids)
        results = []
        
        for presentation_id in presentation_ids:
            self.log_fetch_start(presentation_id)
            
            try:
                presentation = self._client.presentations().get(
                    presentationId=presentation_id
                ).execute()
                
                # Extract text and data from all slides
                slides_data = self._extract_slides_content(presentation)
                
                # Try to extract structured KPI data
                structured_data = self._extract_kpi_data(slides_data)
                
                raw_data = RawKPIData(
                    source=self.source_type,
                    source_id=presentation_id,
                    extracted_at=datetime.now(),
                    raw_data={
                        "title": presentation.get("title", ""),
                        "slides": slides_data,
                        "structured_data": structured_data,
                        "slide_count": len(presentation.get("slides", []))
                    },
                    metadata={
                        "presentation_id": presentation_id,
                        "locale": presentation.get("locale"),
                    }
                )
                results.append(raw_data)
                
                self.log_fetch_complete(
                    presentation_id,
                    len(presentation.get("slides", []))
                )
                
            except Exception as e:
                self.log_fetch_error(presentation_id, e)
                continue
        
        return results
    
    def _extract_slides_content(self, presentation: Dict) -> List[Dict[str, Any]]:
        """
        Extract content from all slides in a presentation.
        
        Args:
            presentation: Google Slides presentation object
        
        Returns:
            List of slide content dictionaries
        """
        slides_data = []
        
        for slide_idx, slide in enumerate(presentation.get("slides", [])):
            slide_content = {
                "slide_number": slide_idx + 1,
                "slide_id": slide.get("objectId"),
                "text_elements": [],
                "tables": []
            }
            
            for element in slide.get("pageElements", []):
                # Extract text from shapes
                if "shape" in element:
                    text = self._extract_shape_text(element["shape"])
                    if text:
                        slide_content["text_elements"].append(text)
                
                # Extract tables
                elif "table" in element:
                    table_data = self._extract_table_data(element["table"])
                    if table_data:
                        slide_content["tables"].append(table_data)
            
            slides_data.append(slide_content)
        
        return slides_data
    
    def _extract_shape_text(self, shape: Dict) -> Optional[str]:
        """Extract text content from a shape element."""
        text_content = []
        
        text_elements = shape.get("text", {}).get("textElements", [])
        for element in text_elements:
            if "textRun" in element:
                content = element["textRun"].get("content", "")
                if content.strip():
                    text_content.append(content.strip())
        
        return " ".join(text_content) if text_content else None
    
    def _extract_table_data(self, table: Dict) -> List[List[str]]:
        """Extract data from a table element."""
        table_data = []
        
        for row in table.get("tableRows", []):
            row_data = []
            for cell in row.get("tableCells", []):
                cell_text = ""
                text_content = cell.get("text", {}).get("textElements", [])
                for element in text_content:
                    if "textRun" in element:
                        cell_text += element["textRun"].get("content", "")
                row_data.append(cell_text.strip())
            table_data.append(row_data)
        
        return table_data
    
    def _extract_kpi_data(self, slides_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Extract structured KPI data from slides content.
        
        Args:
            slides_data: List of slide content dictionaries
        
        Returns:
            Dictionary of extracted KPI data
        """
        all_text = []
        all_tables = []
        
        for slide in slides_data:
            all_text.extend(slide.get("text_elements", []))
            all_tables.extend(slide.get("tables", []))
        
        combined_text = " ".join(all_text)
        
        # Patterns for common KPI formats
        patterns = {
            "csat": r"CSAT[:\s]+(\d+\.?\d*)",
            "containment": r"Containment[:\s]+(\d+\.?\d*)%?",
            "deflection": r"Deflection[:\s]+(\d+\.?\d*)%?",
            "escalation": r"Escalation[:\s]+(\d+\.?\d*)%?",
            "volume": r"(?:Total\s+)?(?:Conversations?|Volume)[:\s]+(\d+[,\d]*)",
            "resolution_time": r"(?:Avg\s+)?Resolution\s+Time[:\s]+(\d+\.?\d*)",
        }
        
        extracted = {}
        for metric, pattern in patterns.items():
            match = re.search(pattern, combined_text, re.IGNORECASE)
            if match:
                value = match.group(1).replace(",", "")
                try:
                    extracted[metric] = float(value)
                except ValueError:
                    continue
        
        # Also try to extract from tables
        for table in all_tables:
            table_kpis = self._parse_kpi_table(table)
            extracted.update(table_kpis)
        
        return extracted
    
    def _parse_kpi_table(self, table: List[List[str]]) -> Dict[str, Any]:
        """
        Parse a table to extract KPI data.
        Assumes first row is header and looks for metric names.
        
        Args:
            table: Table data as list of rows
        
        Returns:
            Dictionary of extracted KPIs
        """
        extracted = {}
        
        if len(table) < 2:
            return extracted
        
        # Try to find header row with metric names
        header = [cell.lower().strip() for cell in table[0]]
        
        metric_mappings = {
            "csat": ["csat", "customer satisfaction", "satisfaction score"],
            "containment": ["containment", "containment rate", "contained"],
            "deflection": ["deflection", "deflection rate", "deflected"],
            "escalation": ["escalation", "escalation rate", "escalated"],
            "volume": ["volume", "conversations", "total conversations", "count"],
        }
        
        for metric, keywords in metric_mappings.items():
            for idx, cell in enumerate(header):
                if any(keyword in cell for keyword in keywords):
                    # Get value from the same column in the next row
                    if len(table) > 1 and len(table[1]) > idx:
                        value_str = table[1][idx].replace("%", "").replace(",", "").strip()
                        try:
                            extracted[metric] = float(value_str)
                        except ValueError:
                            continue
                    break
        
        return extracted
