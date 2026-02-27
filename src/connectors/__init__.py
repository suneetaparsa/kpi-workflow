"""
Connectors package initialization.
"""

from .base import BaseConnector
from .gsheets import GoogleSheetsConnector
from .gmail import GmailConnector
from .gdocs import GoogleDocsConnector
from .gslides import GoogleSlidesConnector

__all__ = [
    "BaseConnector",
    "GoogleSheetsConnector",
    "GmailConnector",
    "GoogleDocsConnector",
    "GoogleSlidesConnector",
]
