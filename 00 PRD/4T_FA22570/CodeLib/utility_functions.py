"""
Utility Functions Module
=========================

This module contains common utility functions used across the trading application.
These functions provide safe data conversion, extraction, and validation utilities.

Functions:
- safe_extract_value: Extract value from tuple or return as-is
- safe_to_float: Safely convert any value to float with fallback
- safe_to_int: Safely convert any value to integer with fallback
- round_to_nearest_strike: Round price to nearest valid strike interval
"""

from typing import Any, Optional
from colorama import Fore, Style
from .utility_print import print_info, print_success, print_warning, print_data
from .constants import SUPPORTED_INDICES, STRIKE_INTERVALS


def safe_extract_value(value: Any) -> Any:
    """Extract value from tuple or return as-is (handles legacy tuple data)."""
    return value[0] if isinstance(value, tuple) else value


def safe_to_float(value: Any, default: float = 0.0) -> float:
    """Safely convert any value to float with fallback."""
    if value is None or value == "":
        return default
    try:
        return float(value)
    except (ValueError, TypeError):
        return default


def safe_to_int(value: Any, default: Optional[int] = None) -> Optional[int]:
    """Safely convert any value to integer with fallback."""
    if value is None or value == "":
        return default
    try:
        return int(float(value))
    except (ValueError, TypeError):
        return default


def round_to_nearest_strike(row: Dict[str, Any]) -> int:
    """
    Round the spot price to the nearest valid strike interval and update row.
    
    Args:
        row: Dictionary containing 'index_name' and 'spot_price'
        
    Returns:
        Rounded strike price as integer
        
    Raises:
        ValueError: If index_name or spot_price is invalid
    """
    try:
        index_name = row.get('index_name')
        price = row.get('spot_price')
        
        # Validate inputs
        if not index_name:
            raise ValueError("index_name not found in row")
        if price is None or not isinstance(price, (int, float)) or price <= 0:
            raise ValueError(f"Invalid spot_price: {price}. Must be a positive number")
        
        index_upper = index_name.upper()
        
        # Get strike interval with fallback
        if index_upper not in SUPPORTED_INDICES:
            print_warning(f"Unknown index {index_name}, using default interval of 100")
            interval = 100
        else:
            interval = STRIKE_INTERVALS[index_upper]
            
        # Calculate rounded strike
        rounded_strike = int(round(price / interval) * interval)
        
        # Update row with strike prices
        row['straddle_strike'] = rounded_strike
        row['middle_strike'] = rounded_strike
        
        # print_info(f"Strike calculation: {price} → {rounded_strike} (interval: {interval})")
        print_success(f"ATM Strike Price: {Fore.GREEN}{rounded_strike}{Style.RESET_ALL}")
        
        return rounded_strike
        
    except ValueError:
        # Re-raise validation errors
        raise
    except Exception as e:
        print_warning(f"Error in strike calculation, using default: {e}")
        # Fallback calculation with default interval
        try:
            price = row.get('spot_price')
            rounded_strike = int(round(price / 100) * 100)
            row['straddle_strike'] = rounded_strike
            row['middle_strike'] = rounded_strike
            print_data("Default Strike Price", rounded_strike, Fore.YELLOW)
            return rounded_strike
        except Exception:
            raise Exception("Failed to calculate strike price with fallback")