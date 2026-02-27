"""
Google Docs connector for fetching KPI data from documents.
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


class GoogleDocsConnector(BaseConnector):
    """Connector for fetching KPI data from Google Docs."""
    
    SCOPES = [
        'https://www.googleapis.com/auth/documents.readonly',
        'https://www.googleapis.com/auth/drive.readonly'
    ]
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config, DataSource.GOOGLE_DOCS)
        self.document_ids = config.get("document_ids", [])
        self.folder_id = config.get("folder_id")
    
    def authenticate(self) -> bool:
        """Authenticate with Google Docs API using service account."""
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
            
            self._client = build('docs', 'v1', credentials=self._credentials)
            self._drive_client = build('drive', 'v3', credentials=self._credentials)
            
            self.logger.info("Successfully authenticated with Google Docs API")
            return True
            
        except Exception as e:
            self.logger.error("Failed to authenticate with Google Docs", error=str(e))
            return False
    
    def validate_connection(self) -> bool:
        """Validate connection by trying to access a document."""
        if not self._client:
            return False
        
        try:
            if self.document_ids:
                self._client.documents().get(
                    documentId=self.document_ids[0]
                ).execute()
            return True
        except Exception as e:
            self.logger.error("Connection validation failed", error=str(e))
            return False
    
    def fetch_data(self, **kwargs) -> List[RawKPIData]:
        """
        Fetch KPI data from configured Google Docs.
        
        Args:
            **kwargs: Optional overrides for document_ids
        
        Returns:
            List of RawKPIData objects containing document data
        """
        if not self._client:
            if not self.authenticate():
                return []
        
        document_ids = kwargs.get("document_ids", self.document_ids)
        results = []
        
        # If folder_id is provided, get all docs from the folder
        if self.folder_id and not document_ids:
            document_ids = self._get_docs_from_folder(self.folder_id)
        
        for doc_id in document_ids:
            self.log_fetch_start(doc_id)
            
            try:
                document = self._client.documents().get(
                    documentId=doc_id
                ).execute()
                
                # Extract text content
                content = self._extract_document_content(document)
                
                # Try to parse structured data (tables, etc.)
                structured_data = self._extract_structured_data(document)
                
                raw_data = RawKPIData(
                    source=self.source_type,
                    source_id=doc_id,
                    extracted_at=datetime.now(),
                    raw_data={
                        "title": document.get("title", ""),
                        "text_content": content,
                        "structured_data": structured_data,
                        "tables": self._extract_tables(document)
                    },
                    metadata={
                        "document_id": doc_id,
                        "revision_id": document.get("revisionId"),
                    }
                )
                results.append(raw_data)
                
                self.log_fetch_complete(doc_id, 1)
                
            except Exception as e:
                self.log_fetch_error(doc_id, e)
                continue
        
        return results
    
    def _get_docs_from_folder(self, folder_id: str) -> List[str]:
        """Get all Google Docs from a folder."""
        try:
            query = f"'{folder_id}' in parents and mimeType='application/vnd.google-apps.document'"
            results = self._drive_client.files().list(
                q=query,
                fields="files(id, name)"
            ).execute()
            
            files = results.get('files', [])
            return [f['id'] for f in files]
        except Exception as e:
            self.logger.error(
                "Failed to list docs from folder",
                folder_id=folder_id,
                error=str(e)
            )
            return []
    
    def _extract_document_content(self, document: Dict) -> str:
        """
        Extract plain text content from a Google Doc.
        
        Args:
            document: Google Docs document object
        
        Returns:
            Plain text content
        """
        content = []
        body = document.get("body", {})
        
        for element in body.get("content", []):
            if "paragraph" in element:
                paragraph = element["paragraph"]
                for elem in paragraph.get("elements", []):
                    if "textRun" in elem:
                        content.append(elem["textRun"].get("content", ""))
        
        return "".join(content)
    
    def _extract_structured_data(self, document: Dict) -> Dict[str, Any]:
        """
        Extract structured KPI data from document content.
        Uses pattern matching to find KPI values.
        
        Args:
            document: Google Docs document object
        
        Returns:
            Dictionary of extracted KPI data
        """
        text = self._extract_document_content(document)
        
        # Patterns for common KPI formats
        patterns = {
            "csat": r"CSAT[:\s]+(\d+\.?\d*)",
            "containment": r"Containment[:\s]+(\d+\.?\d*)%?",
            "deflection": r"Deflection[:\s]+(\d+\.?\d*)%?",
            "escalation": r"Escalation[:\s]+(\d+\.?\d*)%?",
            "volume": r"(?:Total\s+)?(?:Conversations?|Volume)[:\s]+(\d+[,\d]*)",
        }
        
        extracted = {}
        for metric, pattern in patterns.items():
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                value = match.group(1).replace(",", "")
                try:
                    extracted[metric] = float(value)
                except ValueError:
                    continue
        
        return extracted
    
    def _extract_tables(self, document: Dict) -> List[List[List[str]]]:
        """
        Extract tables from a Google Doc.
        
        Args:
            document: Google Docs document object
        
        Returns:
            List of tables (each table is a list of rows)
        """
        tables = []
        body = document.get("body", {})
        
        for element in body.get("content", []):
            if "table" in element:
                table_data = []
                table = element["table"]
                
                for row in table.get("tableRows", []):
                    row_data = []
                    for cell in row.get("tableCells", []):
                        cell_text = ""
                        for content in cell.get("content", []):
                            if "paragraph" in content:
                                for elem in content["paragraph"].get("elements", []):
                                    if "textRun" in elem:
                                        cell_text += elem["textRun"].get("content", "")
                        row_data.append(cell_text.strip())
                    table_data.append(row_data)
                
                tables.append(table_data)
        
        return tables
