"""
Option Chain Module - Simplified and Optimized
================================================

This module handles fetching, enriching, and analyzing option chain data.
It provides clean, structured data for option trading strategies.

Key Functions:
- fetch_option_chain: Get raw option data and enrich with live prices
- print_option_chain_summary: Display formatted summary and calculate straddle prices
- update_option_chain: Backward-compatible wrapper for existing code
"""

import time
from colorama import Fore
import pandas as pd
from typing import Dict, List, Any, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

from .utility_print import (
    print_success, print_info, print_warning, print_error, 
    print_progress, print_header, print_data
)
from .utility_functions import safe_extract_value, safe_to_float, safe_to_int

# ============================================================================
# CORE OPTION CHAIN FUNCTIONS
# ============================================================================

def get_live_quotes_parallel(api, exchange: str, chain_items: List[Dict], row: Dict[str, Any]) -> List[Dict]:
    """
    Fetch live quotes for all option chain items using parallel processing.
    
    Args:
        api: Trading API client
        exchange: Exchange name (NSE, BSE, etc.)
        chain_items: Raw option chain data from API
        row: Dictionary containing trading parameters
        
    Returns:
        List of enriched option data with live quotes
    """
    if not chain_items:
        print_warning("No option chain items to enrich")
        return []

    def enrich_single_option(item: Dict) -> Dict:
        """Get live quote for a single option and merge with chain data."""
        token = item.get('token')
        
        # Retry logic: Try 5 times to get live quotes
        for attempt in range(1, 6):
            try:
                live_quotes = api.get_quotes(exchange=exchange, token=token) or {}
                if live_quotes:
                    try:
                        return {
                            'exchange': live_quotes.get('exchange') or exchange,
                            'token': live_quotes.get('token'),
                            'instruments': live_quotes.get('instname'),
                            'symbolName': live_quotes.get('symname'),
                            'option_type': live_quotes.get('optt'),
                            'expiry_date': live_quotes.get('exd'),
                            'strike_price': safe_to_int(live_quotes.get('strprc')),
                            'symbol': live_quotes.get('tsym'),
                            'last_price': safe_to_float(live_quotes.get('lp')),
                        }
                    except Exception as e:
                        print_warning(f"Error processing live quotes for {token}: {e}")
                        break  # Fallback if processing fails
            except Exception as e:
                if attempt < 5:
                    print_warning(f"Attempt {attempt}/5 failed for token {token}: {str(e)}")
                    time.sleep(0.5)  # Wait before retrying
                else:
                    print_warning(f"All 5 attempts failed for token {token}: {str(e)}")
        
        # Fallback: Use original item data with absolute difference calculation
        straddle_strike = safe_to_int(safe_extract_value(row.get('straddle_strike')))
        strike_price = safe_to_int(item.get('strprc'))
        fallback_price = abs(straddle_strike - strike_price) if straddle_strike and strike_price else 0
        
        return {
            'exchange': exchange,
            'token': item.get('token'),
            'instruments': item.get('instname'),
            'symbolName': item.get('symname'),
            'option_type': item.get('optt'),
            'expiry_date': item.get('exd'),
            'strike_price': strike_price,
            'symbol': item.get('tsym'),
            'last_price': fallback_price,
        }

    # print_progress("Fetching live quotes in parallel")
    start_time = time.time()
    
    # Use parallel processing for better performance
    max_workers = min(30, len(chain_items))
    enriched_items = []
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(enrich_single_option, item) for item in chain_items]
        for future in as_completed(futures):
            enriched_items.append(future.result())
    
    elapsed_time = time.time() - start_time
    print_success(f"Option chain fetched with {len(enriched_items)} live prices in {elapsed_time:.2f}s")
    
    # Sort by strike_price then by option_type
    enriched_items.sort(key=lambda x: (x.get('strike_price', 0), x.get('option_type', '')))
    
    return enriched_items

def create_clean_dataframe(enriched_items: List[Dict]) -> pd.DataFrame:
    """
    Convert enriched option items to a clean, structured DataFrame.
    
    Args:
        enriched_items: List of enriched option data
        
    Returns:
        Clean pandas DataFrame with proper types and structure
    """
    if not enriched_items:
        return pd.DataFrame()
    
    # Create DataFrame
    df = pd.DataFrame(enriched_items)
    
    # Ensure all required columns exist
    required_columns = ['token', 'symbol', 'option_type', 'strike_price', 'last_price', 'exchange']
    for col in required_columns:
        if col not in df.columns:
            df[col] = None
    
    # Clean and standardize data types
    df['strike_price'] = pd.to_numeric(df['strike_price'], errors='coerce')
    df['last_price'] = pd.to_numeric(df['last_price'], errors='coerce').fillna(0.0)
    df['option_type'] = df['option_type'].astype(str).str.upper()
    
    # Remove invalid options (no price or invalid strike)
    df = df.dropna(subset=['strike_price'])
    df = df[df['last_price'] > 0]
    
    # Sort by strike price for easier analysis
    df = df.sort_values('strike_price').reset_index(drop=True)
    
    return df

def fetch_option_chain(row: Dict[str, Any]) -> pd.DataFrame:

    api = row.get('api')
    print_progress("Option chain fetching...")
    
    start_time = time.time()
    
    # Extract parameters from row (handle legacy tuple format)
    exchange = safe_extract_value(row.get('exchange_fno'))
    symbol = safe_extract_value(row.get('chain_token'))
    straddle_strike = safe_extract_value(row.get('straddle_strike'))
    count = safe_to_int(safe_extract_value(row.get('option_chain_count', 10)), 10)
    
    # Validate required parameters
    if not exchange:
        raise ValueError("exchange_fno is required")
    if not symbol:
        raise ValueError("chain_token (symbol) is required")
     
    try:
        # Step 1: Fetch raw option chain from API
        # print_info(f"Fetching {count} strikes around {straddle_strike} for {symbol}")
        
        api_start = time.time()
        chain_result = api.get_option_chain(
            exchange=exchange,
            tradingsymbol=symbol,
            strikeprice=straddle_strike,
            count=count
        )
        api_time = time.time() - api_start
        # print_progress(f"API call completed in {api_time:.2f}s")
        
        # Validate API response
        if not chain_result or 'values' not in chain_result or not chain_result['values']:
            raise Exception("Invalid option chain response from API")
        
        raw_chain_items = chain_result['values']
        # print_info(f"Received {len(raw_chain_items)} raw option items")
        
        # Step 2: Enrich with live quotes
        enriched_items = get_live_quotes_parallel(api, exchange, raw_chain_items, row)
        
        # Step 3: Create clean DataFrame
        clean_df = create_clean_dataframe(enriched_items)
        
        elapsed_time = time.time() - start_time
        print_success(f"Option chain processing completed in {elapsed_time:.2f}s. Final dataset: {len(clean_df)} valid options")
        # print_success(f"Final dataset: {len(clean_df)} valid options")
        
        # Step 4: Generate summary report
        print_option_chain_summary(row, clean_df)
        
        return clean_df
        
    except Exception as e:
        print_error(f"Error fetching option chain: {str(e)}")
        raise

def print_option_chain_summary(row: Dict[str, Any], df: pd.DataFrame):
    """
    Print a comprehensive summary of the option chain and calculate straddle data.
    
    Args:
        row: Trading parameters dictionary (will be updated with results)
        df: Clean option chain DataFrame
    """
    # print_header(" OPTION CHAIN ANALYSIS ")
    
    
    if df.empty:
        print_warning("No option data available for analysis")
        return
    
    try:
        # Separate CE and PE options
        ce_options = df[df['option_type'] == 'CE'].copy()
        pe_options = df[df['option_type'] == 'PE'].copy()
        
        # Store in row for external use
        row['option_chain_ce'] = ce_options.to_dict('records')
        row['option_chain_pe'] = pe_options.to_dict('records')
        
        # Calculate strike gap
        if len(df) >= 2:
            unique_strikes = sorted(df['strike_price'].unique())
            if len(unique_strikes) >= 2:
                gap = unique_strikes[1] - unique_strikes[0]
                row['strikes_gap'] = int(gap) if gap == int(gap) else gap
        
        # Print basic statistics
        # print_data("Total Options", len(df), Fore.GREEN)
        # print_data("CE Options", len(ce_options), Fore.CYAN)
        # print_data("PE Options", len(pe_options), Fore.YELLOW)
        # if row['strikes_gap']:
            # print_data("Strike Gap", row['strikes_gap'], Fore.MAGENTA)
        
        # Calculate straddle if requested
        requested_strike = safe_to_int(safe_extract_value(row.get('straddle_strike')))
        if requested_strike:
            calculate_straddle_price(row, ce_options, pe_options, requested_strike)
        
        # Show all options
        # display_all_options(ce_options, pe_options)
        
    except Exception as e:
        print_error(f"Error in option chain summary: {str(e)}")
    
    # print_progress("Option chain analysis completed")

def calculate_straddle_price(row: Dict[str, Any], ce_df: pd.DataFrame, pe_df: pd.DataFrame, strike: float):
    """Calculate straddle price for a specific strike."""
    try:
        # Find matching options at the strike
        ce_at_strike = ce_df[ce_df['strike_price'] == strike]
        pe_at_strike = pe_df[pe_df['strike_price'] == strike]
        
        if not ce_at_strike.empty and not pe_at_strike.empty:
            ce_price = float(ce_at_strike.iloc[0]['last_price'])
            pe_price = float(pe_at_strike.iloc[0]['last_price'])
            straddle_price = ce_price + pe_price
            
            # Store results
            row['straddle_price'] = straddle_price
            
            # Display results
            # print_header(" STRADDLE CALCULATION ")
            print_data(f"Strike {int(strike)}", f"CE: ₹{ce_price} + PE: ₹{pe_price}", Fore.GREEN)
            print_data("Straddle Price", f"₹{straddle_price:.2f}", Fore.GREEN)
        else:
            missing = []
            if ce_at_strike.empty:
                missing.append("CE")
            if pe_at_strike.empty:
                missing.append("PE")
            print_warning(f"Cannot calculate straddle - missing {'/'.join(missing)} at strike {int(strike)}")
            
    except Exception as e:
        print_warning(f"Error calculating straddle: {str(e)}")

def display_all_options(ce_df: pd.DataFrame, pe_df: pd.DataFrame):
    """Display all options for comprehensive review."""
    
    if not ce_df.empty:
        print_header(f" ALL {len(ce_df)} CE OPTIONS ")
        for _, option in ce_df.iterrows():
            symbol = option.get('symbol', option.get('token', 'N/A'))
            strike = int(option['strike_price']) if pd.notna(option['strike_price']) else 'N/A'
            price = f"₹{option['last_price']:.2f}" if pd.notna(option['last_price']) else 'N/A'
            print_data(f"{symbol}", f"Strike: {strike}, Price: {price}", Fore.CYAN)
    
    if not pe_df.empty:
        print_header(f" ALL {len(pe_df)} PE OPTIONS ")
        for _, option in pe_df.iterrows():
            symbol = option.get('symbol', option.get('token', 'N/A'))
            strike = int(option['strike_price']) if pd.notna(option['strike_price']) else 'N/A'
            price = f"₹{option['last_price']:.2f}" if pd.notna(option['last_price']) else 'N/A'
            print_data(f"{symbol}", f"Strike: {strike}, Price: {price}", Fore.YELLOW)

# ============================================================================
# BACKWARD COMPATIBILITY
# ============================================================================

def update_option_chain(row: Dict[str, Any]) -> bool:
    """
    Legacy wrapper function for backward compatibility.
    
    Args:
        api: Trading API client
        row: Trading parameters dictionary
        
    Returns:
        True if data was successfully fetched, False otherwise
    """
    try:
        df = fetch_option_chain(row)
        row['option_chain_df'] = df  # Store DataFrame for advanced users
        return not df.empty
    except Exception as e:
        print_error(f"update_option_chain failed: {e}")
        return False
