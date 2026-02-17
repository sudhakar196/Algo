import time
import gc
from typing import Dict, Any, List
from datetime import datetime
from colorama import Fore

from .constants import DISPLAY_INTERVAL, CLEANUP_INTERVAL, LIMIT_DISPLAY_INTERVAL
from .files import try_add_strategies
from .api_limits import show_limit
from .utility_print import print_highlight, print_closed_strategy, print_error, print_info, print_warning, print_closed_trades, print_stategies_at_intervel, clear_terminal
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
        time_spent_for_limits = current_time - last_limit_display_time
        if time_spent_for_limits >= LIMIT_DISPLAY_INTERVAL:
            last_limit_display_time = current_time
            show_limit(api, display=1)
            total_strategies = len(strategies)
            print_info(f"Stategies count {total_strategies}")
            
        # Add any new strategies that may have become available
        try_add_strategies(api, strategies)

        # Execute all active strategies
        start_and_monitor_strategies(strategies)
        
        # Move completed strategies to closed list
        move_closed_strategies(strategies, closed_strategies)
        
        # Periodic PNL display
        current_time_obj = datetime.now().time()
        skip_time_start = datetime.strptime("15:23:00", '%H:%M:%S').time()
        skip_time_end = datetime.strptime("15:30:00", '%H:%M:%S').time()
        current_time = time.time()
        time_spent_for_display = current_time - last_display_time
        if (time_spent_for_display >= DISPLAY_INTERVAL and 
            not (skip_time_start <= current_time_obj <= skip_time_end)):
            calculate_and_display_pnl(strategies, closed_strategies)
            last_display_time = current_time
            show_limit(api, display=1)
            
        # Periodic cleanup to optimize memory usage
        current_time = time.time()
        current_time_obj = datetime.now().time()
        skip_time_start = datetime.strptime("15:23:00", '%H:%M:%S').time()
        if current_time_obj < skip_time_start:
           time_spent_for_cleanup = current_time - last_cleanup_time
           if time_spent_for_cleanup >= CLEANUP_INTERVAL:
            clear_terminal()
            gc.collect()
            last_cleanup_time = current_time
            print_stategies_at_intervel(strategies, closed_strategies)
            show_limit(api, display=1)
   
    # Display final results when all strategies are completed
    if closed_strategies:
        # print_success("All strategies completed successfully!")
        print_closed_trades(closed_strategies)
        calculate_and_display_pnl(strategies, closed_strategies)
    else:
        print_warning("No strategies were executed.")
    
    print_info("Trading session ended.")


def start_and_monitor_strategies(strategies: List[Dict[str, Any]]) -> None:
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
                trade_handler_start(row)
                continue
            else:
                # Manage existing trade
                trade_handler_monitor(row)

            # Check if strategy should be closed (either by time or completion)
            should_close = (check_and_update_trade_to_closed(row) or 
                          check_and_update_trade_end_time(row))
            
            # Close strategy if needed
            if should_close:
                print_closed_strategy(f"{strategy_name} - {strategy_num}")
                trade_close(row)
                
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
