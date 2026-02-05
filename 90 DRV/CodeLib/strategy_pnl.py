"""
Strategy PnL calculation and display module.

This module provides comprehensive PnL calculation and display functions for trading strategies,
including real-time unrealized PnL calculation, portfolio-level aggregation, and formatted display.
"""

import time
from typing import Any, Dict, List
from colorama import Fore, Style
from .utility_functions import safe_to_float, safe_to_int
from .display_format import (
    print_success,
    print_error,
    print_progress,
    print_warning,
    print_pnl_amount
)
    
def is_display_time_allowed() -> bool:
    """
    Check if current time is allowed for PnL display.
    Avoid display between 15:20:00 and 15:29:00.
    
    Returns:
        True if display is allowed, False otherwise
    """
    try:
        current_time = time.time()
        current_struct = time.localtime(current_time)
        current_hour = current_struct.tm_hour
        current_min = current_struct.tm_min
        
        # Check if time is between 15:20:00 and 15:29:59
        if current_hour == 15 and 20 <= current_min <= 29:
            return False
            
        return True
        
    except Exception:
        # If there's any error in time calculation, allow display
        return True

def collect_all_tokens_from_strategies(strategies: list) -> list:
    """
    Collect all unique tokens from active strategies for batch price fetching.
    
    Args:
        strategies: List of active strategy dictionaries
        
    Returns:
        List of dictionaries with 'token' and 'exchange' keys
    """
    tokens_set = set()
    tokens_list = []
    
    for strategy in strategies:
        try:
            # Get all orders in a single list
            all_orders = (
                (strategy.get('main_orders_CE') or []) +
                (strategy.get('main_orders_PE') or []) +
                (strategy.get('hedge_orders') or [])
            )
            
            # Process all orders at once
            for order in all_orders:
                if not order or not order.get('token'):
                    continue
                    
                token = order['token']
                exchange = order.get('exchange', 'NFO')
                token_key = f"{token}_{exchange}"
                
                if token_key not in tokens_set:
                    tokens_set.add(token_key)
                    tokens_list.append({'token': token, 'exchange': exchange})
                        
        except Exception as e:
            print_warning(f"Error collecting tokens from strategy: {e}")
    
    return tokens_list


def get_basket_live_quotes(api, tokens_list: list) -> Dict[str, float]:
    """
    Get live quotes for multiple tokens using basket API call for efficiency.
    
    Args:
        api: Trading API instance
        tokens_list: List of dictionaries with 'token' and 'exchange' keys
        
    Returns:
        Dictionary mapping token to last price
    """
    if not tokens_list:
        return {}
    
    live_prices = {}
    
    try:
        # Group tokens by exchange for efficient batch processing
        exchange_tokens = {}
        for token_info in tokens_list:
            exchange = token_info.get('exchange')
            token = token_info.get('token')
            if token:
                if exchange not in exchange_tokens:
                    exchange_tokens[exchange] = []
                exchange_tokens[exchange].append(token)
        
        # Fetch quotes for each exchange
        for exchange, tokens in exchange_tokens.items():
            try:
                # For multiple tokens, we'll use individual calls but cache results
                for token in tokens:
                    try:
                        quotes = api.get_quotes(exchange=exchange, token=token)
                        if quotes and 'lp' in quotes:
                            live_prices[token] = safe_to_int(quotes['lp'])
                    except Exception as e:
                        print_warning(f"Failed to get quote for token {token}: {e}")
                        live_prices[token] = 0.0
                        
            except Exception as e:
                print_warning(f"Error fetching quotes for exchange {exchange}: {e}")
                
    except Exception as e:
        print_error(f"Error in get_basket_live_quotes: {e}")
        
    return live_prices


def calculate_order_amounts(row: Dict[str, Any], straddle_orders: List[Dict[str, Any]], hedge_orders: List[Dict[str, Any]]) -> tuple[float, List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Calculate order amounts and categorize orders by option type.
    
    Args:
        row: Trading parameters containing orders_amount
        straddle_orders: List of straddle orders to process
        hedge_orders: List of hedge orders to process
        
    Returns:
        Tuple containing:
        - order_amount: Total calculated order amount
        - ce_orders: List of CE type orders
        - pe_orders: List of PE type orders
    """
    ce_orders = []
    pe_orders = []
    order_amount = safe_to_float(row.get('orders_amount', 0))
    
    # Process sell orders (straddle)
    for order in straddle_orders or []:
        if not order:
            continue
            
        # Categorize by option type
        option_type = order.get('option_type')
        if option_type == 'CE':
            ce_orders.append(order)
        elif option_type == 'PE':
            pe_orders.append(order)
            
        # Calculate order value
        final_prc = order.get('final_prc')
        qty = order.get('qty')    
        if final_prc and qty:
            try:
                order_value = safe_to_float(final_prc) * safe_to_float(qty)
                order_amount += order_value
            except (ValueError, TypeError):
                print_error(f"Invalid final_prc or qty in order: {final_prc}, {qty}")
    
    # Process buy orders (hedge)
    for order in hedge_orders or []:
        if not order:
            continue
            
        final_prc = order.get('final_prc')
        qty = order.get('qty')    
        if final_prc and qty:
            try:
                order_value = safe_to_float(final_prc) * safe_to_float(qty) * -1
                order_amount += order_value
            except (ValueError, TypeError):
                print_error(f"Invalid final_prc or qty in order: {final_prc}, {qty}")
                
    return order_amount, ce_orders, pe_orders


def calculate_strike_move_pnl(row: Dict[str, Any], buy_orders: List[Dict[str, Any]], sell_orders: List[Dict[str, Any]]) -> float:
    """
    Calculate realized PnL from buy and sell orders when moving strikes.
    
    Args:
        row: Trading parameters containing orders_amount
        buy_orders: List of buy orders to process
        sell_orders: List of sell orders to process
        
    Returns:
        float: Updated orders_amount including realized PnL
    """
    orders_amount = row['orders_amount'] if row.get('orders_amount') is not None else 0
    
    # Cost from buy orders
    for buy_order in buy_orders:
        final_prc = buy_order.get('final_prc')
        qty = buy_order.get('qty')    
        if final_prc and qty:
            try:
                orders_amount = orders_amount + ((safe_to_int(final_prc) * safe_to_int(qty)) * -1)
            except (ValueError, TypeError):
                print_error(f"Invalid final_prc or qty in buy order: {final_prc}, {qty}")
    
    # Income from sell orders
    for sell_order in sell_orders:
        final_prc = sell_order.get('final_prc')
        qty = sell_order.get('qty')    
        if final_prc and qty:
            try:
               orders_amount = orders_amount + safe_to_int(final_prc) * safe_to_int(qty)
            except (ValueError, TypeError):
                print_error(f"Invalid final_prc or qty in old sell order: {final_prc}, {qty}")
    
    return orders_amount

def calculate_strategy_unrealized_pnl(row: Dict, live_prices: Dict[str, float]) -> float:
    """
    Calculate unrealized PnL for a single strategy using live prices.
    
    Args:
        strategy_row: Strategy dictionary containing order information
        live_prices: Dictionary mapping token to current live price
        
    Returns:
        Unrealized PnL for the strategy
    """
    live_orders_amount = 0.0
    
    try:
        # Safely get order lists with empty list fallback
        ce_orders = row.get('main_orders_CE', []) or []
        pe_orders = row.get('main_orders_PE', []) or []
        hedge_orders = row.get('hedge_orders', []) or []
        
        # Process all orders
        for order in ce_orders + pe_orders + hedge_orders:
            if not order or not order.get('final_prc'):
                continue
                
            token = order.get('token')
            if not token or token not in live_prices:
                continue
                
            quantity = safe_to_int(order.get('qty', 0))
            current_price = live_prices[token]
            order_amount = current_price * quantity
            
            # Adjust for transaction type
            if order.get('transaction_type') == 'S':  # Sell order
                order_amount = -order_amount
            
            live_orders_amount += order_amount

    except Exception as e:
        print_warning(f"Error calculating unrealized PnL for strategy: {e}")
        live_orders_amount = 0.0

    return live_orders_amount

def calculate_and_display_pnl(api, active_strategies: list, closed_strategies: list):
    """
    Calculate and display comprehensive PnL for all strategies.
    
    This function:
    1. Calculates realized PnL from closed strategies
    2. Calculates both realized and unrealized PnL for active strategies
    3. Displays total, realized, and unrealized PnL with color coding
    4. Only displays if time conditions are met (not between 15:20-15:29)
    
    Args:
        api: Trading API instance
        active_strategies: List of active strategy dictionaries
        closed_strategies: List of closed strategy dictionaries
    """
    try:
        # Check if display time is allowed
        if not is_display_time_allowed():
            return
        
        print_progress("Calculating Portfolio PnL")
        start_time = time.time()
        
        # Initialize PnL totals
        total_realized_pnl = 0.0
        total_open_orders_amount = 0.0
        total_orders_amount = 0.0
        # Calculate realized PnL from closed strategies
        for strategy in closed_strategies:
            try:
                realized_pnl = strategy.get('pnl_realized')
                if realized_pnl:
                    total_realized_pnl += safe_to_float(realized_pnl)
            except Exception as e:
                print_warning(f"Error processing closed strategy PnL: {e}")
        
        # Process active strategies
        if active_strategies:
            # Collect all tokens from active strategies for efficient batch fetching
            all_tokens = collect_all_tokens_from_strategies(active_strategies)
            
            # Get live prices for all tokens at once
            live_prices = {}
            if all_tokens:
                live_prices = get_basket_live_quotes(api, all_tokens)
            
            # Calculate PnL for each active strategy
            for strategy in active_strategies:
                try:
                    # Add realized PnL from active strategy
                    orders_amount = strategy.get('orders_amount')
                    if orders_amount:
                        total_orders_amount += safe_to_int(orders_amount)

                    # Calculate and add unrealized PnL
                    open_orders_amount = calculate_strategy_unrealized_pnl(strategy, live_prices)
                    total_open_orders_amount += open_orders_amount
                    strategy['pnl_total'] = safe_to_int(open_orders_amount) + safe_to_int(orders_amount)
                except Exception as e:
                    strategy_num = strategy.get('strategy_number')
                    print_warning(f"Error calculating PnL for strategy {strategy_num}: {e}")
        
        # Calculate total PnL
        total_pnl = total_realized_pnl + total_orders_amount + total_open_orders_amount
        
        # Display individual active strategy PnL details first
        elapsed_time = time.time() - start_time
        current_time_str = time.strftime("%H:%M:%S", time.localtime())
        
        if active_strategies:
            print(f"\n{Fore.CYAN}{'='*80}{Style.RESET_ALL}")
            print(f"{Fore.CYAN}📋 INDIVIDUAL ACTIVE STRATEGIES PnL at {current_time_str}{Style.RESET_ALL}")
            print(f"{Fore.CYAN}{'='*80}{Style.RESET_ALL}")
            
            for strategy in active_strategies:
                try:
                    strategy_num = strategy.get('strategy_number')
                    strategy_name = strategy.get('strategy_name')
                    
                    # Get PnL values for this strategy
                    strategy_total = safe_to_float(strategy.get('pnl_total'))

                    # Format with colors

                    total_str = print_pnl_amount(strategy_total)
                    
                    print(f"{Fore.YELLOW}{strategy_num} ({strategy_name}):{Style.RESET_ALL}",f" - {total_str}")
                    
                    
                except Exception as e:
                    strategy_num = strategy.get('strategy_number', 'Unknown')
                    print_warning(f"Error displaying PnL for strategy {strategy_num}: {e}")
        
        # Display portfolio summary
        print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}📊 PORTFOLIO PnL SUMMARY at {current_time_str}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
        
        # Format and display PnL values
        total_pnl_str = print_pnl_amount(total_pnl)
        print(f"{Fore.WHITE}Total PnL     : {total_pnl_str}")
        print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
        print_progress("Portfolio PnL calculated", elapsed_time)
        
    except Exception as e:
        print_error(f"Error in calculate_and_display_pnl: {e}")