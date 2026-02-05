"""
Trade Management Module
======================

This module manages ongoing option trading strategies by routing them to 
appropriate strategy handlers. It serves as the central dispatcher for 
active trade management operations.

Key Features:
- Strategy validation and routing
- Centralized error handling
- Support for multiple option strategies
- Strategy execution orchestration
- Trading session processing loop
"""

import time
import gc
import datetime
from typing import Dict, Any, List
from .execute_7straddle import manage_7straddle
from .execute_3straddle import manage_3straddle
from .execute_straddle import manage_straddle
from .execute_strangle import manage_strangle
from .execute_buy_hedge import manage_buy_hedge
from .display_format import (
    print_error, print_info, print_success, print_warning, print_strategy, print_progress,
    print_closed_strategies, print_strategies_at_interval, clear_terminal
)
from .constants import TRADING_STRATEGIES
from .files import try_add_strategies
from .trade_close import check_and_update_trade_end_time, check_and_update_trade_to_closed, trade_close
from .strategy_manage import should_skip_strategy_trade_closed, should_skip_strategy_trade_start_time, move_closed_strategies
from .trade_start import trade_start
from .strategy_pnl import calculate_and_display_pnl
from .api_limits import show_limit

def trade_manage(api, row: Dict[str, Any]) -> None:
    """
    Manage ongoing trading strategies by routing to appropriate handlers.
    
    This function validates the strategy and dispatches it to the correct
    management handler for ongoing trade operations like monitoring, 
    adjustments, and position management.
    
    Args:
        api: Trading API instance with required methods
        row: Dictionary containing strategy parameters including:
            - strategy_name: Name of the trading strategy (required)
            - All other strategy-specific parameters
            
    Raises:
        ValueError: If strategy_name is missing or unknown
        NotImplementedError: If strategy handler is not implemented
        Exception: Any errors from strategy execution
    """
    # Validate strategy name
    strategy_name = row.get('strategy_name')
    if not strategy_name:
        raise ValueError("Strategy name is required in row data")
        
    strategy_upper = strategy_name.upper()
    
    if strategy_upper not in TRADING_STRATEGIES:
        available = ", ".join(TRADING_STRATEGIES.keys())
        raise ValueError(f"Unknown strategy: {strategy_name}. Available: {available}")
    
    # Strategy management handlers mapping
    strategy_handlers = {
        "7STRADDLE": manage_7straddle,
        "3STRADDLE": manage_3straddle,
        "STRADDLE": manage_straddle,
        "STRANGLE": manage_strangle,
        "BUYHEDGE": manage_buy_hedge,
    }
    
    # Get and execute handler
    handler = strategy_handlers.get(strategy_upper)
    if not handler:
        raise NotImplementedError(f"Strategy handler for {strategy_name} not implemented")
    
    try:
        handler(api, row)
    except Exception as e:
        print_error(f"Error managing {strategy_name} strategy: {str(e)}")
        raise


def execute_strategy(api, strategies: List[Dict[str, Any]]) -> None:
    """
    Execute strategies: start new ones, manage active ones, and close completed ones.
    
    Processes all strategies in the list, handling each according to its current state:
    - Skips strategies not yet at start time or already closed
    - Starts new strategies (trade_count == 0)
    - Manages ongoing strategies (trade_count > 0)
    - Closes completed strategies based on time or completion conditions
    
    Args:
        api: Trading API instance with required methods
        strategies: List of strategy dictionaries to process
    """
    
    total_strategies = len(strategies)
    for index, row in enumerate(strategies, 1):
        try:
            # Skip strategies that haven't reached their trade_start_time
            if should_skip_strategy_trade_start_time(row):
                continue
            
            # Skip strategies that are already closed
            if should_skip_strategy_trade_closed(row):
                continue
            
            strategy_num = row.get('strategy_number')
            strategy_name = row.get('strategy_name')
            # print_progress(f"Executing strategy {strategy_num} ({index}/{total_strategies})")

            # Execute strategy based on current state
            if row['trade_count'] == 0:
                # Start new trade
                print_strategy(f"STARTING {strategy_num} ({strategy_name})")
                trade_start(api, row)
            else:
                # Manage existing trade
                # print_info(f"Managing active {strategy_name} strategy {strategy_num}")
                trade_manage(api, row)

            # Check if strategy should be closed (either by time or completion)
            should_close = (check_and_update_trade_to_closed(row) or 
                          check_and_update_trade_end_time(row))
            
            if should_close:
                print_info(f"Closing {strategy_name} strategy {strategy_num}")
                trade_close(api, row)
                
        except Exception as e:
            strategy_num = row.get('strategy_number')
            print_error(f"Error executing strategy {strategy_num}: {e}")


def process_strategies(api, strategies: List[Dict[str, Any]]) -> None:
    """
    Main processing loop for active strategies.
    
    Continuously processes strategies until all are completed:
    - Executes active strategies
    - Moves completed strategies to closed list
    - Displays periodic status updates
    - Performs cleanup operations
    
    Args:
        api: Trading API instance with required methods
        strategies: List of strategy dictionaries to process
    """
    if not strategies:
        print_warning("No strategies loaded. Exiting.")
        return

    closed_strategies = []
    last_display_time = time.time()
    last_cleanup_time = time.time()
    
    # Configuration constants
    DISPLAY_INTERVAL = 300  # Display PnL every 5 minutes
    CLEANUP_INTERVAL = 1200  # Cleanup every 20 minutes (reduced frequency)
    
    while strategies:
        current_time = time.time()
        
        # Add any new strategies that may have become available
        try_add_strategies(strategies)
        
        # Display current status
        # print_info(f"Active strategies: {len(strategies)} | Closed strategies: {len(closed_strategies)}")
        
        # Execute all active strategies
        execute_strategy(api, strategies)
        
        # Move completed strategies to closed list
        move_closed_strategies(strategies, closed_strategies)
        
        # Periodic status display
        if current_time - last_display_time >= DISPLAY_INTERVAL:
            # Skip display between 15:20:00 and 15:30:00
            current_dt = datetime.datetime.fromtimestamp(current_time)
            current_time_str = current_dt.strftime('%H:%M:%S')
            if not ('15:20:00' <= current_time_str < '15:30:00'):
                calculate_and_display_pnl(api, strategies, closed_strategies)
                show_limit(api, display=1)
            last_display_time = current_time
            
        # Periodic cleanup to optimize memory usage
        if current_time - last_cleanup_time >= CLEANUP_INTERVAL:
            # Only perform cleanup before 15:20:00
            current_dt = datetime.datetime.fromtimestamp(current_time)
            current_time_str = current_dt.strftime('%H:%M:%S')
            if current_time_str < '15:20:00':
                clear_terminal()
                gc.collect()
                print_strategies_at_interval(strategies, closed_strategies)
                show_limit(api, display=1)
            last_cleanup_time = current_time
   
    # Display final results when all strategies are completed
    if closed_strategies:
        print_success("All strategies completed successfully!")
        print_closed_strategies(closed_strategies)
    else:
        print_warning("No strategies were executed.")
    
    print_info("Trading session ended.")

