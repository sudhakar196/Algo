"""
Live price fetching module for trading APIs.

This module provides functions to fetch real-time spot prices for various indices
from trading APIs with comprehensive error handling and validation.
"""

import time
from typing import Any, Dict
from colorama import Fore, Style
from .utility_functions import safe_to_float, safe_to_int
from .utility_print import (
    print_success,
    print_error,
    print_progress,
    print_warning
)
from .constants import (
    SUPPORTED_INDICES,
    SPOT_EXCHANGES,
    SYMBOL_TOKENS,
)


def index_live_price(api, index_name: str) -> int:
    """
    Fetch current live price for the given index without logging.
    
    Args:
        api: Trading API instance with get_quotes method
        index_name: Name of the index (e.g., 'NIFTY', 'BANKNIFTY')
        
    Returns:
        Current spot price as integer
        
    Raises:
        ValueError: If index is not supported
        Exception: If API call fails or spot price is unavailable
    """
    try:
        # Validate index (should already be done in trade_start, but double-check)
        index_upper = index_name.upper()
        if index_upper not in SUPPORTED_INDICES:
            raise ValueError(f"Unsupported index: {index_name}")
            
        exchange = SPOT_EXCHANGES[index_upper]
        symbol = SYMBOL_TOKENS[index_upper]

        # Retry get_quotes until a valid spot price ('lp') is returned or timeout
        api_timeout = 5.0
        retry_delay = 0.2
        api_start = time.time()
        quotes = None
        while time.time() - api_start < api_timeout:
            quotes = api.get_quotes(exchange=exchange, token=symbol)
            if quotes and isinstance(quotes, dict) and quotes.get('lp'):
                break
            time.sleep(retry_delay)
            retry_delay = min(1.0, retry_delay * 2)

        # Validate API response
        if not quotes or not isinstance(quotes, dict):
            raise Exception(f"Invalid API response for {index_name}: {quotes}")

        if 'lp' not in quotes or not quotes['lp']:
            raise Exception(f"Spot price (lp) not available in response for {index_name}")

        # Convert to integer with proper error handling
        try:
            spot_price = int(float(quotes['lp']))
        except (ValueError, TypeError):
            raise Exception(f"Invalid spot price format for {index_name}: {quotes['lp']}")

        return spot_price
        
    except ValueError:
        raise
    except Exception as e:
        print_error(f"Error fetching spot price for {index_name}: {str(e)}")
        raise


def fetch_spot_price(row: Dict[str, Any]) -> int:

    # Expecting `row` to contain `api` and `index_name` keys
    #print_progress("Fetching spot price")
    start_time = time.time()

    try:
        api = row.get('api')
        index_name = row.get('index_name')
        if not api:
            raise ValueError("API instance missing in row['api']")
        if not index_name:
            raise ValueError("Index name missing in row['index_name']")

        # Validate index
        index_upper = index_name.upper()
        if index_upper not in SUPPORTED_INDICES:
            raise ValueError(f"Unsupported index: {index_name}")

        exchange = SPOT_EXCHANGES[index_upper]
        symbol = SYMBOL_TOKENS[index_upper]

        # Time the get_quotes API call and retry until a valid 'lp' is returned or timeout
        api_timeout = 5.0
        retry_delay = 0.2
        api_start = time.time()
        quotes = None
        while time.time() - api_start < api_timeout:
            quotes = api.get_quotes(exchange=exchange, token=symbol)
            if quotes and isinstance(quotes, dict) and quotes.get('lp'):
                break
            time.sleep(retry_delay)
            retry_delay = min(1.0, retry_delay * 2)

        # Validate API response
        if not quotes or not isinstance(quotes, dict):
            raise Exception(f"Invalid API response for {index_name}: {quotes}")

        if 'lp' not in quotes or not quotes['lp']:
            raise Exception(f"Spot price (lp) not available in response for {index_name}")

        # Convert to integer with proper error handling
        try:
            spot_price = int(float(quotes['lp']))
        except (ValueError, TypeError):
            raise Exception(f"Invalid spot price format for {index_name}: {quotes['lp']}")

        elapsed_time = time.time() - start_time
        # update the caller-provided row with spot info
        row['spot_price'] = spot_price
        row['exchange'] = SPOT_EXCHANGES[index_upper]
        print_success(f"{index_name} Spot Price: {Fore.GREEN}{spot_price}{Style.RESET_ALL}")
        return spot_price

    except ValueError:
        raise
    except Exception as e:
        print_error(f"Error fetching spot price for {row.get('index_name', 'unknown')}: {str(e)}")
        raise

def live_option_quote(api, item: Dict) -> Dict:
        """Get live quote for a single option and merge with chain data."""
        try:
            token = item.get('token')
            exchange = item.get('exchange')
            live_quotes = api.get_quotes(exchange=exchange, token=token)
            item['last_price'] = safe_to_float(live_quotes.get('lp'))
        except Exception as e:
            print_warning(f"Failed to get live quote for {item.get('token', 'unknown')}: {e}")



