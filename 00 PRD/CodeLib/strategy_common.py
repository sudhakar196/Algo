"""
Trading module for initiating and managing option trading strategies.

This module provides the main entry point for starting trades across various
option trading strategies with comprehensive market data fetching and validation.
"""

import time
import pandas as pd
from typing import Dict, Any, Optional
from colorama import Fore, Style
from .option_chain import fetch_option_chain
from .utility_functions import round_to_nearest_strike
from .api_limits import show_limit
from .api_live_price import fetch_spot_price, index_live_price
from .utility_print import (
    print_amount_indian_style,
    print_line,
    print_strategy,
    print_success,
    print_info,
    print_warning,
    print_error,
    print_header,
    print_highlight,
    print_data,
    print_progress,
)
from .constants import (
    SUPPORTED_INDICES,
    TRADING_STRATEGIES,
    SPOT_EXCHANGES,
    FNO_EXCHANGES,
    FREEZE_QUANTITIES
)


def validate_trade_parameters(row: Dict[str, Any]) -> None:
    """
    Validate required trading parameters.
    
    Args:
        row: Dictionary containing trading parameters
        
    Raises:
        ValueError: If required parameters are missing or invalid
    """
    # Validate required parameters
    required_params = ['strategy_name', 'index_name', 'trade_lot_size']
    for param in required_params:
        if param not in row or row[param] is None:
            raise ValueError(f"Required parameter '{param}' is missing or None")
    
    # Validate index name
    index_upper = row['index_name'].upper()
    if index_upper not in SUPPORTED_INDICES:
        supported = ", ".join(SUPPORTED_INDICES.keys())
        raise ValueError(f"Unsupported index: {row['index_name']}. Supported: {supported}")
    
    # Validate strategy name  
    strategy_upper = row['strategy_name'].upper()
    if strategy_upper not in TRADING_STRATEGIES:
        supported = ", ".join(TRADING_STRATEGIES.keys())
        raise ValueError(f"Unsupported strategy: {row['strategy_name']}. Supported: {supported}")
    
    # Validate lot size
    if not isinstance(row['trade_lot_size'], (int, float)) or row['trade_lot_size'] <= 0:
        raise ValueError(f"Invalid trade_lot_size: {row['trade_lot_size']}. Must be positive")


def calculate_trade_quantities(row: Dict[str, Any]) -> Dict[str, int]:
    """
    Calculate trading quantities based on lot size and freeze limits.
    
    Args:
        row: Dictionary containing:
            - trade_lot_size: Number of lots to trade
            - lot_size: Size of one lot  
            - freeze_quantity: Maximum quantity before freeze
        
    Returns:
        Dictionary with calculated quantities (also updates row in-place)
    """
    trade_lot_size = row.get('trade_lot_size', 1)
    lot_size = row.get('lot_size', 0)
    freeze_quantity = row.get('freeze_quantity', 0)
    
    quantities = {
        'total_quantity': trade_lot_size * lot_size,
        'onelot_quantity': lot_size,
        'split_quantity': freeze_quantity
    }
    # Update row with quantities and lot information
    row.update(quantities)
    row.update({
        'chain_token': row.get('symbol'),
        'exchange_fno': row.get('exchange'),
        'close_today': row.get('close_today')
    })
    return quantities





# ============================================================================
# MARKET DATA FUNCTIONS  
# ============================================================================

def fetch_lot_size_info(row: Dict[str, Any]) -> Dict[str, Any]:
    """
    Fetch lot size and related information for options trading.
    
    Args:
        row: Dictionary containing:
            - api: Trading API instance with searchscrip and get_security_info methods
            - index_name: Name of the index (validated before calling)
            - straddle_strike: Straddle strike price for the option
            - option_type: Option type ('CE' or 'PE'), defaults to 'CE'
        
    Returns:
        Dictionary containing:
            - lot_size: Number of units per lot
            - freeze_quantity: Maximum quantity allowed before freeze
            - symbol: Trading symbol
            - exchange: Exchange name
            
    Raises:
        ValueError: If parameters are invalid
        Exception: If API calls fail or data is unavailable
    """
    # print_progress("Fetching lot size information")
    start_time = time.time()
    
    try:
        api = row.get('api')
        index_name = row.get('index_name')
        straddle_strike = row.get('straddle_strike')
        option_type = 'CE'
        
        if not api:
            raise ValueError("API instance missing in row['api']")
        if not index_name:
            raise ValueError("Index name missing in row['index_name']")
        if not straddle_strike:
            raise ValueError("Straddle strike missing in row['straddle_strike']")
        
        # Validate parameters
        if not isinstance(straddle_strike, (int, float)) or straddle_strike <= 0:
            raise ValueError(f"Invalid straddle_strike: {straddle_strike}")
        
        if option_type not in ['CE', 'PE']:
            raise ValueError(f"Invalid option_type: {option_type}. Must be 'CE' or 'PE'")
            
        index_upper = index_name.upper()
        exchange = FNO_EXCHANGES[index_upper]
        
        search_text = f"{index_name} {straddle_strike} {option_type}"
        # print_info(f"Searching for: {search_text}")
        
        # Time the searchscrip API call
        api_start = time.time()
        search_result = api.searchscrip(exchange=exchange, searchtext=search_text)
        api_time = time.time() - api_start
        # print_progress(f"API [searchscrip] completed", api_time)
        
        # Validate search result
        if not search_result or not isinstance(search_result, dict):
            raise Exception(f"Invalid searchscrip response for {search_text}")
            
        if 'values' not in search_result or not search_result['values']:
            raise Exception(f"No results found for {search_text}")
        
        # Get first matching result
        scrip_info = pd.DataFrame(search_result['values']).iloc[0]
        symbol = scrip_info.get('tsym')
        token = scrip_info.get('token')
        
        if not symbol or not token:
            raise Exception(f"Symbol ({symbol}) or token ({token}) not found in search results")
        
        # Time the get_security_info API call
        api_start = time.time()
        security_info = api.get_security_info(exchange=exchange, token=token)
        api_time = time.time() - api_start
        print_progress(f"API [get_security_info] completed", api_time)
        
        # Validate security info
        if not security_info or not isinstance(security_info, dict):
            raise Exception(f"Invalid security info response for {symbol}")
        
        # Extract and validate lot size and freeze quantity
        try:
            lot_size = int(float(security_info.get('ls', 0)))
            freeze_quantity = int(float(security_info.get('frzqty', 0)))
            
            # Use FREEZE_QUANTITIES fallback if freeze_quantity is not found or is 0
            if freeze_quantity <= 0:
                freeze_quantity = FREEZE_QUANTITIES.get(index_upper)
                print_info(f"Using fallback freeze quantity: {freeze_quantity} for {index_name}")
            
            expiry_date = security_info.get('exd')
            current_date = time.strftime("%d-%b-%Y")
            if expiry_date and expiry_date != current_date:
                close_today = True
        except (ValueError, TypeError):
            raise Exception("Invalid lot size or freeze quantity format")
        
        if lot_size <= 0:
            raise Exception(f"Invalid lot size: {lot_size}")
        
        
        maximum_lots_per_order = freeze_quantity / lot_size
        
        # Check if maximum_lots_per_order is an integer
        if not maximum_lots_per_order.is_integer():
            freeze_quantity = int(maximum_lots_per_order) * lot_size
           
        elapsed_time = time.time() - start_time
        print_success(f"Symbol: {Fore.CYAN}{symbol}{Style.RESET_ALL}")
        # print_data("Lot Size", lot_size, Fore.GREEN)
        # print_data("Freeze Quantity", freeze_quantity, Fore.YELLOW)
        # print_data("Maximum lots per order", int(maximum_lots_per_order), Fore.MAGENTA)
        # print_progress("Lot size info fetched", elapsed_time)
        
        lot_info = {
            'lot_size': lot_size,
            'freeze_quantity': freeze_quantity,
            'symbol': symbol,
            'exchange': exchange,
            'close_today': close_today
        }
        # Update row with lot information
        row.update(lot_info)
        return lot_info
        
    except ValueError:
        raise
    except Exception as e:
        print_error(f"Error fetching lot size info for {search_text}: {str(e)}")
        raise


def update_spot_price(row: Dict[str, Any]) -> Optional[int]:
    """
    Legacy function - use fetch_spot_price instead.
    
    Args:
        api: Trading API instance
        row: Dictionary to update with spot price information
        
    Returns:
        Spot price if successful, None if failed
        
    Deprecated:
        Use fetch_spot_price directly for better error handling.
    """
    print_warning("DEPRECATED: update_spot_price - use fetch_spot_price instead")
    
    try:
        # fetch_spot_price now accepts the `row` dict and updates it
        spot = fetch_spot_price(row)
        return spot
    except Exception as e:
        print_error(f"Legacy function update_spot_price failed: {e}")
        return None


def update_lot_size(row: Dict[str, Any]) -> bool:
    """
    Legacy function - use fetch_lot_size_info instead.
    
    Args:
        api: Trading API instance
        row: Dictionary to update with lot size information
        
    Returns:
        True if successful, False if failed
        
    Deprecated:
        Use fetch_lot_size_info directly for better error handling.
    """
    print_warning("DEPRECATED: update_lot_size - use fetch_lot_size_info instead")
    
    try:
        api = row.get('api')
        index_name = row.get('index_name', 'NIFTY')
        spot_price = row.get('spot_price', 0)
        option_type = row.get('option_type', 'CE')
        
        if spot_price <= 0:
            print_error("Invalid spot price for lot size calculation")
            return False
        
        round_to_nearest_strike(row)
        
        lot_info = fetch_lot_size_info(row)
        
        # Calculate quantities (now accepts `row` and updates it)
        calculate_trade_quantities(row)
        
        return True
        
    except Exception as e:
        print_error(f"Legacy function update_lot_size failed: {e}")
        return False