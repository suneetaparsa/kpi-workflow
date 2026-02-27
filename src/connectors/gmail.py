"""
Gmail connector for fetching KPI data from email attachments.
"""

import os
import base64
import io
from typing import List, Dict, Any, Optional
from datetime import datetime

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
import pandas as pd

from .base import BaseConnector
from ..models import RawKPIData, DataSource
from ..utils import get_env_variable


class GmailConnector(BaseConnector):
    """Connector for fetching KPI data from Gmail attachments."""
    
    SCOPES = [
        'https://www.googleapis.com/auth/gmail.readonly'
    ]
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config, DataSource.GMAIL)
        self.labels = config.get("labels", [])
        self.search_query = config.get("search_query", "")
        self.attachment_types = config.get("attachment_types", [".xlsx", ".csv"])
    
    def authenticate(self) -> bool:
        """Authenticate with Gmail API using service account."""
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
            
            # For Gmail, we might need delegated credentials
            user_email = get_env_variable("GMAIL_USER_EMAIL")
            if user_email:
                self._credentials = self._credentials.with_subject(user_email)
            
            self._client = build('gmail', 'v1', credentials=self._credentials)
            
            self.logger.info("Successfully authenticated with Gmail API")
            return True
            
        except Exception as e:
            self.logger.error("Failed to authenticate with Gmail", error=str(e))
            return False
    
    def validate_connection(self) -> bool:
        """Validate connection by checking Gmail access."""
        if not self._client:
            return False
        
        try:
            self._client.users().getProfile(userId='me').execute()
            return True
        except Exception as e:
            self.logger.error("Connection validation failed", error=str(e))
            return False
    
    def fetch_data(self, **kwargs) -> List[RawKPIData]:
        """
        Fetch KPI data from email attachments.
        
        Args:
            **kwargs: Optional overrides for search_query
        
        Returns:
            List of RawKPIData objects containing attachment data
        """
        if not self._client:
            if not self.authenticate():
                return []
        
        search_query = kwargs.get("search_query", self.search_query)
        results = []
        
        try:
            self.log_fetch_start("gmail_search")
            
            # Search for emails matching the query
            messages_result = self._client.users().messages().list(
                userId='me',
                q=search_query,
                maxResults=50
            ).execute()
            
            messages = messages_result.get('messages', [])
            
            for message in messages:
                message_id = message['id']
                
                try:
                    # Get the full message
                    msg = self._client.users().messages().get(
                        userId='me',
                        id=message_id
                    ).execute()
                    
                    # Extract attachments
                    attachments = self._extract_attachments(msg)
                    
                    if attachments:
                        raw_data = RawKPIData(
                            source=self.source_type,
                            source_id=message_id,
                            extracted_at=datetime.now(),
                            raw_data={
                                "subject": self._get_header(msg, "Subject"),
                                "from": self._get_header(msg, "From"),
                                "date": self._get_header(msg, "Date"),
                                "attachments": attachments
                            },
                            metadata={
                                "message_id": message_id,
                                "thread_id": msg.get("threadId"),
                                "attachment_count": len(attachments)
                            }
                        )
                        results.append(raw_data)
                
                except Exception as e:
                    self.logger.warning(
                        f"Failed to process message {message_id}",
                        error=str(e)
                    )
                    continue
            
            self.log_fetch_complete("gmail_search", len(results))
            
        except Exception as e:
            self.log_fetch_error("gmail_search", e)
        
        return results
    
    def _get_header(self, message: Dict, header_name: str) -> Optional[str]:
        """Extract a header value from a message."""
        headers = message.get("payload", {}).get("headers", [])
        for header in headers:
            if header["name"].lower() == header_name.lower():
                return header["value"]
        return None
    
    def _extract_attachments(self, message: Dict) -> List[Dict[str, Any]]:
        """
        Extract and parse attachments from a message.
        
        Args:
            message: Gmail message object
        
        Returns:
            List of parsed attachment data
        """
        attachments = []
        message_id = message['id']
        payload = message.get("payload", {})
        
        parts = payload.get("parts", [])
        if not parts:
            parts = [payload]
        
        for part in parts:
            filename = part.get("filename", "")
            
            # Check if this is an attachment we want
            if not any(filename.endswith(ext) for ext in self.attachment_types):
                continue
            
            attachment_id = part.get("body", {}).get("attachmentId")
            
            if attachment_id:
                try:
                    attachment = self._client.users().messages().attachments().get(
                        userId='me',
                        messageId=message_id,
                        id=attachment_id
                    ).execute()
                    
                    data = base64.urlsafe_b64decode(attachment['data'])
                    
                    # Parse the attachment based on type
                    parsed_data = self._parse_attachment(filename, data)
                    
                    if parsed_data is not None:
                        attachments.append({
                            "filename": filename,
                            "data": parsed_data,
                            "size": len(data)
                        })
                
                except Exception as e:
                    self.logger.warning(
                        f"Failed to process attachment {filename}",
                        error=str(e)
                    )
        
        return attachments
    
    def _parse_attachment(
        self,
        filename: str,
        data: bytes
    ) -> Optional[List[Dict[str, Any]]]:
        """
        Parse attachment data based on file type.
        
        Args:
            filename: Name of the attachment file
            data: Raw file data
        
        Returns:
            Parsed data as list of records
        """
        try:
            if filename.endswith('.xlsx'):
                df = pd.read_excel(io.BytesIO(data))
                return df.to_dict('records')
            
            elif filename.endswith('.csv'):
                df = pd.read_csv(io.BytesIO(data))
                return df.to_dict('records')
            
            else:
                return None
        
        except Exception as e:
            self.logger.warning(
                f"Failed to parse attachment {filename}",
                error=str(e)
            )
            return None
