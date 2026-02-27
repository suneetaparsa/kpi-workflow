"""
Base connector class for data sources.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime

from ..models import RawKPIData, DataSource
from ..utils import get_logger


class BaseConnector(ABC):
    """Abstract base class for all data source connectors."""
    
    def __init__(self, config: Dict[str, Any], source_type: DataSource):
        self.config = config
        self.source_type = source_type
        self.logger = get_logger(f"connector.{source_type.value}")
        self._credentials = None
        self._client = None
    
    @abstractmethod
    def authenticate(self) -> bool:
        """
        Authenticate with the data source.
        
        Returns:
            True if authentication successful, False otherwise
        """
        pass
    
    @abstractmethod
    def fetch_data(self, **kwargs) -> List[RawKPIData]:
        """
        Fetch data from the source.
        
        Returns:
            List of RawKPIData objects
        """
        pass
    
    @abstractmethod
    def validate_connection(self) -> bool:
        """
        Validate the connection to the data source.
        
        Returns:
            True if connection is valid, False otherwise
        """
        pass
    
    def is_enabled(self) -> bool:
        """Check if this connector is enabled in config."""
        return self.config.get("enabled", False)
    
    def create_raw_kpi_data(
        self,
        source_id: str,
        raw_data: Dict[str, Any],
        metadata: Optional[Dict[str, Any]] = None
    ) -> RawKPIData:
        """
        Create a RawKPIData object from fetched data.
        
        Args:
            source_id: Identifier for the specific source (e.g., spreadsheet ID)
            raw_data: The raw data extracted
            metadata: Optional metadata about the extraction
        
        Returns:
            RawKPIData object
        """
        return RawKPIData(
            source=self.source_type,
            source_id=source_id,
            extracted_at=datetime.now(),
            raw_data=raw_data,
            metadata=metadata or {}
        )
    
    def log_fetch_start(self, source_id: str):
        """Log the start of a data fetch operation."""
        self.logger.info(
            f"Starting data fetch from {self.source_type.value}",
            source_id=source_id
        )
    
    def log_fetch_complete(self, source_id: str, record_count: int):
        """Log the completion of a data fetch operation."""
        self.logger.info(
            f"Completed data fetch from {self.source_type.value}",
            source_id=source_id,
            records=record_count
        )
    
    def log_fetch_error(self, source_id: str, error: Exception):
        """Log an error during data fetch."""
        self.logger.error(
            f"Error fetching data from {self.source_type.value}",
            source_id=source_id,
            error=str(error)
        )
