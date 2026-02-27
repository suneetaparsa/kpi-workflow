"""
Helper utilities for KPI Workflow.
"""

import os
import yaml
from datetime import datetime, date, timedelta
from typing import Dict, Any, Optional, Tuple
from pathlib import Path


def load_yaml_config(file_path: str) -> Dict[str, Any]:
    """Load a YAML configuration file."""
    with open(file_path, 'r') as f:
        return yaml.safe_load(f)


def get_project_root() -> Path:
    """Get the project root directory."""
    return Path(__file__).parent.parent.parent


def load_config() -> Dict[str, Any]:
    """Load the main configuration file."""
    config_path = get_project_root() / "config" / "config.yaml"
    return load_yaml_config(str(config_path))


def load_thresholds() -> Dict[str, Any]:
    """Load the thresholds configuration file."""
    thresholds_path = get_project_root() / "config" / "thresholds.yaml"
    return load_yaml_config(str(thresholds_path))


def get_week_range(reference_date: Optional[date] = None) -> Tuple[date, date]:
    """
    Get the start and end dates for a week.
    Week starts on Monday and ends on Sunday.
    
    Args:
        reference_date: Reference date (defaults to today)
    
    Returns:
        Tuple of (week_start, week_end)
    """
    if reference_date is None:
        reference_date = date.today()
    
    # Find Monday of the current week
    days_since_monday = reference_date.weekday()
    week_start = reference_date - timedelta(days=days_since_monday)
    week_end = week_start + timedelta(days=6)
    
    return week_start, week_end


def get_previous_week_range(reference_date: Optional[date] = None) -> Tuple[date, date]:
    """
    Get the start and end dates for the previous week.
    
    Args:
        reference_date: Reference date (defaults to today)
    
    Returns:
        Tuple of (week_start, week_end)
    """
    if reference_date is None:
        reference_date = date.today()
    
    current_week_start, _ = get_week_range(reference_date)
    previous_week_start = current_week_start - timedelta(days=7)
    previous_week_end = previous_week_start + timedelta(days=6)
    
    return previous_week_start, previous_week_end


def calculate_percentage_change(
    current: float,
    previous: float
) -> Optional[float]:
    """
    Calculate percentage change between two values.
    
    Args:
        current: Current value
        previous: Previous value
    
    Returns:
        Percentage change or None if previous is 0
    """
    if previous == 0:
        return None
    return ((current - previous) / previous) * 100


def calculate_percentage_point_change(
    current: float,
    previous: float
) -> float:
    """
    Calculate percentage point change (absolute difference).
    
    Args:
        current: Current value (percentage)
        previous: Previous value (percentage)
    
    Returns:
        Percentage point change
    """
    return current - previous


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """
    Safely divide two numbers, returning default if denominator is 0.
    
    Args:
        numerator: The numerator
        denominator: The denominator
        default: Default value if division by zero
    
    Returns:
        Result of division or default
    """
    if denominator == 0:
        return default
    return numerator / denominator


def format_percentage(value: Optional[float], decimal_places: int = 1) -> str:
    """Format a value as a percentage string."""
    if value is None:
        return "N/A"
    return f"{value:.{decimal_places}f}%"


def format_change_indicator(change: Optional[float]) -> str:
    """Format a change value with up/down indicator."""
    if change is None:
        return "N/A"
    if change > 0:
        return f"↑ {change:.1f}%"
    elif change < 0:
        return f"↓ {abs(change):.1f}%"
    else:
        return "→ 0.0%"


def generate_report_id(prefix: str = "RPT") -> str:
    """Generate a unique report ID."""
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    return f"{prefix}-{timestamp}"


def generate_alert_id(prefix: str = "ALT") -> str:
    """Generate a unique alert ID."""
    import uuid
    return f"{prefix}-{uuid.uuid4().hex[:8].upper()}"


def get_env_variable(name: str, default: Optional[str] = None) -> Optional[str]:
    """Get an environment variable with optional default."""
    return os.environ.get(name, default)


def require_env_variable(name: str) -> str:
    """Get a required environment variable or raise an error."""
    value = os.environ.get(name)
    if value is None:
        raise EnvironmentError(f"Required environment variable '{name}' is not set")
    return value


def parse_date_string(date_str: str, formats: list = None) -> Optional[date]:
    """
    Parse a date string using multiple formats.
    
    Args:
        date_str: Date string to parse
        formats: List of date formats to try
    
    Returns:
        Parsed date or None if parsing fails
    """
    if formats is None:
        formats = [
            "%Y-%m-%d",
            "%m/%d/%Y",
            "%d/%m/%Y",
            "%Y/%m/%d",
            "%B %d, %Y",
            "%b %d, %Y",
        ]
    
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt).date()
        except ValueError:
            continue
    
    return None


def sanitize_flow_name(flow_name: str) -> str:
    """Sanitize a flow name for consistent identification."""
    return flow_name.strip().lower().replace(" ", "_").replace("-", "_")


def chunk_list(lst: list, chunk_size: int) -> list:
    """Split a list into chunks of specified size."""
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]
