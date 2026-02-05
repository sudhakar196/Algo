import time
import gc
from typing import Dict, Any, List
from datetime import datetime
from colorama import Fore

from .constants import DISPLAY_INTERVAL, CLEANUP_INTERVAL, LIMIT_DISPLAY_INTERVAL
from .files import try_add_strategies
from .api_limits import show_limit
from .utility_print import print_success, print_error, print_info, print_warning, print_closed_trades, print_stategies_at_intervel, clear_terminal
from .strategy_pnl import calculate_and_display_pnl
from .trade_handlers import trade_handler_monitor, trade_handler_start
from .trade_close import check_and_update_trade_end_time, check_and_update_trade_to_closed, trade_close


def process_strategies(api, strategies: List[Dict[str, Any]]) -> None:

    if not strategies:
        print_warning("No strategies loaded. Exiting.")
        return

    closed_strategies = []
    last_display_time = time.time()
    last_cleanup_time = time.time()
    last_limit_display_time = time.time()

    
    while strategies:

        current_time = time.time()

        if current_time - last_limit_display_time >= LIMIT_DISPLAY_INTERVAL:
            last_limit_display_time = current_time
            show_limit(api, display=1)
            total_strategies = len(strategies)
            print_info(f"Stategies count {total_strategies}")
            
        # Add any new strategies that may have become available
        try_add_strategies(strategies)


        
        # Execute all active strategies
        start_and_monitor_strategies(api, strategies)
        
        # Move completed strategies to closed list
        move_closed_strategies(strategies, closed_strategies)
        
        # Periodic PNL display
        if current_time - last_display_time >= DISPLAY_INTERVAL:
            calculate_and_display_pnl(api, strategies, closed_strategies)
            last_display_time = current_time
            show_limit(api, display=1)
            
        # Periodic cleanup to optimize memory usage
        if current_time - last_cleanup_time >= CLEANUP_INTERVAL:
            clear_terminal()
            gc.collect()
            last_cleanup_time = current_time
            print_stategies_at_intervel(strategies, closed_strategies)
            show_limit(api, display=1)
   
    # Display final results when all strategies are completed
    if closed_strategies:
        # print_success("All strategies completed successfully!")
        print_closed_trades(closed_strategies)
    else:
        print_warning("No strategies were executed.")
    
    print_info("Trading session ended.")


def start_and_monitor_strategies(api, strategies: List[Dict[str, Any]]) -> None:
    """Start and monitor trading strategies."""
     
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

            # Execute strategy based on current state
            if row['trade_count'] == 0:
                # Start new trade
                trade_handler_start(api, row)
                continue
            else:
                # Manage existing trade
                trade_handler_monitor(api, row)

            # Check if strategy should be closed (either by time or completion)
            should_close = (check_and_update_trade_to_closed(row) or 
                          check_and_update_trade_end_time(row))
            
            if should_close:
                print_info(f"Closing {strategy_name} strategy {strategy_num}")
                trade_close(api, row)
                
        except Exception as e:
            strategy_num = row.get('strategy_number')
            print_error(f"Error executing strategy {strategy_num}: {e}")


def move_closed_strategies(strategies, closed_strategies):
    """Moves strategies marked as trade_closed to the closed_strategies list and removes them from strategies."""
    closed_set = set()
    for row in closed_strategies:
        sn = row.get('strategy_number')
        if sn:
            closed_set.add(sn)
    for row in strategies[:]:
        if row.get('trade_closed'):
            sn = row.get('strategy_number')
            if sn not in closed_set:
                closed_strategies.append(row)
                closed_set.add(sn)
            strategies.remove(row)


def should_skip_strategy_trade_start_time(row):
    """Returns True if the strategy should be skipped based on trade_start_time."""
    trade_start_time = row.get('trade_start_time')
    if trade_start_time:
        try:
            start_time_obj = datetime.strptime(trade_start_time, '%H:%M:%S').time()
            return datetime.now().time() < start_time_obj
        except Exception as e:
            print(Fore.RED + f"Error parsing trade_start_time for strategy_number {row.get('strategy_number')}: {e}")
            return True
    return False


def should_skip_strategy_trade_closed(row):
    """Returns True if the strategy should be skipped based on trade_closed."""
    trade_closed = row.get('trade_closed')
    if trade_closed:
        return True
    return False
