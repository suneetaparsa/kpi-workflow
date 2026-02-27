"""
Logging utility for KPI Workflow.
Provides structured logging with JSON output support.
"""

import logging
import sys
from datetime import datetime
from typing import Optional
import json


class JSONFormatter(logging.Formatter):
    """Custom JSON formatter for structured logging."""
    
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        # Add extra fields
        if hasattr(record, "extra_data"):
            log_data["extra"] = record.extra_data
        
        return json.dumps(log_data)


class KPILogger:
    """Custom logger for KPI workflow with context support."""
    
    def __init__(
        self,
        name: str,
        level: str = "INFO",
        log_format: str = "json",
        log_file: Optional[str] = None
    ):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(getattr(logging, level.upper()))
        
        # Clear existing handlers
        self.logger.handlers = []
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        
        if log_format == "json":
            console_handler.setFormatter(JSONFormatter())
        else:
            console_handler.setFormatter(
                logging.Formatter(
                    "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
                )
            )
        
        self.logger.addHandler(console_handler)
        
        # File handler (optional)
        if log_file:
            import os
            os.makedirs(os.path.dirname(log_file), exist_ok=True)
            file_handler = logging.FileHandler(log_file)
            file_handler.setFormatter(JSONFormatter())
            self.logger.addHandler(file_handler)
    
    def _log_with_context(
        self,
        level: int,
        message: str,
        **context
    ):
        """Log with additional context data."""
        record = self.logger.makeRecord(
            self.logger.name,
            level,
            "",
            0,
            message,
            (),
            None
        )
        if context:
            record.extra_data = context
        self.logger.handle(record)
    
    def info(self, message: str, **context):
        """Log info message with context."""
        self._log_with_context(logging.INFO, message, **context)
    
    def warning(self, message: str, **context):
        """Log warning message with context."""
        self._log_with_context(logging.WARNING, message, **context)
    
    def error(self, message: str, **context):
        """Log error message with context."""
        self._log_with_context(logging.ERROR, message, **context)
    
    def debug(self, message: str, **context):
        """Log debug message with context."""
        self._log_with_context(logging.DEBUG, message, **context)
    
    def critical(self, message: str, **context):
        """Log critical message with context."""
        self._log_with_context(logging.CRITICAL, message, **context)


def get_logger(name: str, config: Optional[dict] = None) -> KPILogger:
    """Get a configured logger instance."""
    if config is None:
        config = {}
    
    return KPILogger(
        name=name,
        level=config.get("level", "INFO"),
        log_format=config.get("format", "json"),
        log_file=config.get("file")
    )
