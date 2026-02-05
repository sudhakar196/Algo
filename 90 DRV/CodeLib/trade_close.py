from datetime import datetime
from typing import Dict, Any
from colorama import Fore, Style
from timeit import default_timer

from .strategy_pnl import print_pnl_amount
from .api_live_price import live_option_quote
from .strategy_defaults import reset_order_components
from .order_common import update_order_details
from .api_orders import cancel_basket_orders, execute_basket_buy_orders, execute_basket_sell_orders, update_orders_status
from .display_format import print_success, print_info, print_warning, print_error

def check_and_update_trade_end_time(row):
    """
    Checks if the current time is past the trade_end_time for the given strategy row.
    If so, sets trade_closed to True and prints a message.
    Returns True if the strategy should be skipped (trade ended), False otherwise.
    """
    trade_end_time = row.get('trade_end_time')
    if trade_end_time:
        try:
            end_time_obj = datetime.strptime(trade_end_time, '%H:%M:%S').time()
            now_time_obj = datetime.now().time()
            if now_time_obj > end_time_obj:
                row['trade_closed'] = True
                print(Fore.YELLOW + f"Closing trade for strategy_number {row.get('strategy_number')} as current time {now_time_obj} > trade_end_time {end_time_obj}" + Style.RESET_ALL)
                return True
        except Exception as e:
            print(Fore.RED + f"Error parsing trade_end_time for strategy_number {row.get('strategy_number')}: {e}" + Style.RESET_ALL)
    return False

def check_and_update_trade_to_closed(row):
    """
    Check if all order lists (main_orders, stoploss_order, rentry_order) are empty.
    If all lists are empty, update trade_closed to True and return True.
    
    Args:
        row (dict): Strategy row containing order information
        
    Returns:
        bool: True if trade was closed (all order lists empty), False otherwise
    """
    try:
        # Get order lists from the strategy row
        main_orders = row.get('main_orders_CE', []) + row.get('main_orders_PE', [])
        stoploss_order = row.get('stoploss_order', [])
        rentry_order = row.get('rentry_order', [])
        
        # Check if all order lists are empty
        if not main_orders and not stoploss_order and not rentry_order:
            # Update trade_closed flag to True
            row['trade_closed'] = True
            
            strategy_num = row.get('strategy_number', 'Unknown')
            print(f"Strategy {strategy_num}: All orders completed. Trade marked as closed.")
            
            return True
            
        return False
        
    except Exception as e:
        strategy_num = row.get('strategy_number', 'Unknown')
        print(f"Error checking trade closure for strategy {strategy_num}: {e}")
        return False

def trade_close(api, row: Dict[str, Any]) -> None:
    """
    Close out a completed trading strategy.
    
    This function handles the closure of a trading strategy by performing
    necessary cleanup operations and finalizing any open positions.
    
    Args:
        api: Trading API instance with required methods
        row: Dictionary containing strategy parameters including:
            - strategy_name: Name of the trading strategy (required)
            - All other strategy-specific parameters
    """
    
    # Perform cleanup operations for the strategy
    strategy_name = row.get('strategy_name')
    if not strategy_name:
        raise ValueError("Strategy name is required in row data")

    print_info(f"Starting trade closure for {strategy_name}")

    # Get all order data
    main_orders_ce = row.get('main_orders_CE', [])
    main_orders_pe = row.get('main_orders_PE', [])
    hedge_orders = row.get('hedge_orders', [])
    stoploss_order_ce = row.get('stoploss_order_ce', [])
    stoploss_order_pe = row.get('stoploss_order_pe', [])
    rentry_order_ce = row.get('rentry_order_ce', [])
    rentry_order_pe = row.get('rentry_order_pe', [])
    closed_order_ce = row.get('closed_order_ce', [])
    closed_order_pe = row.get('closed_order_pe', [])
    
    strategy_name = row.get("strategy_name")
    trade_count = row.get('trade_count') + 1
    try:
        # Step 1: Cancel stoploss and re-entry orders
        print_info("Step 1: Cancelling stoploss and re-entry orders...")
        
        all_cancel_orders = stoploss_order_ce + stoploss_order_pe + rentry_order_ce + rentry_order_pe
        
        if all_cancel_orders:
            cancel_basket_orders(api, all_cancel_orders)
            print_success(f"Cancelled {len(all_cancel_orders)} stoploss and re-entry orders")
        else:
            print_warning("No stoploss or re-entry orders to cancel")
        
        # Step 2: Clear the cancelled order lists
        row['stoploss_order_ce'] = []
        row['stoploss_order_pe'] = []
        row['rentry_order_ce'] = []
        row['rentry_order_pe'] = []
        
        # Step 3: Buy back all main orders (close short positions)
        print_info("Step 2: Buying back main orders to close short positions...")
        
        buy_orders = []
        
        if main_orders_ce:
            for i, main_order in enumerate(main_orders_ce):
                # Create buy order to close the short position
                buy_order = main_order.copy()
                # Reset order components for buying
                reset_order_components(buy_order)
                live_option_quote(api, buy_order)
                qty = buy_order.get('qty')
                buy_order = update_order_details(buy_order, strategy_name, f"BCE{trade_count}_{i+1}", qty, 1.25)               
                buy_orders.append(buy_order)
                

        if main_orders_pe:
            for i, main_order in enumerate(main_orders_pe):
                # Create buy order to close the short position
                buy_order = main_order.copy()
                # Reset order components for buying
                reset_order_components(buy_order)
                live_option_quote(api, buy_order)
                qty = buy_order.get('qty')
                buy_order = update_order_details(buy_order, strategy_name, f"BPE{trade_count}_{i+1}", qty, 1.25)               
                buy_orders.append(buy_order)
                

        executed_buy_orders = []

        if buy_orders:
            start_time = default_timer()
            executed_buy_orders = execute_basket_buy_orders(api, buy_orders)
            execution_time = default_timer() - start_time
            print_info(f"Main orders closing execution time: {execution_time:.3f} seconds")
            
        
        # Step 4: Sell all hedge orders (close long positions)
        print_info("Step 3: Selling hedge orders to close long positions...")
        
        sell_orders = []
        
        if hedge_orders:
            for i, hedge_order in enumerate(hedge_orders):
                # Create sell order to close the long position
                sell_order = hedge_order.copy()
                # Reset order components for selling
                reset_order_components(sell_order)
                live_option_quote(api, sell_order)
                qty = sell_order.get('qty')
                sell_order = update_order_details(sell_order, strategy_name, f"SHE{trade_count}_{i+1}", qty, 0.75)              
                sell_orders.append(sell_order)
                
        
        executed_sell_orders = []
        if sell_orders:
            start_time = default_timer()
            executed_sell_orders = execute_basket_sell_orders(api, sell_orders)
            execution_time = default_timer() - start_time
            print_info(f"Hedge orders closing execution time: {execution_time:.3f} seconds")
        
        # Update order status
        if executed_buy_orders:
            executed_buy_orders = update_orders_status(api, executed_buy_orders)

        if executed_sell_orders:
            executed_sell_orders = update_orders_status(api, executed_sell_orders)

        # Step 5: Move all orders to closed order lists
        print_info("Step 4: Moving orders to closed positions...")
        
        # Move original main orders and their closing buy orders to closed lists
        ce_close_orders = [order for order in executed_buy_orders if order.get('option_type') == 'CE']
        pe_close_orders = [order for order in executed_buy_orders if order.get('option_type') == 'PE']
        
        # Add original main orders to closed lists
        closed_order_ce.extend(main_orders_ce)
        closed_order_pe.extend(main_orders_pe)
        
        # Add closing buy orders to closed lists
        closed_order_ce.extend(ce_close_orders)
        closed_order_pe.extend(pe_close_orders)
        
        # Add original hedge orders and their closing sell orders to closed lists
        closed_order_ce.extend([order for order in hedge_orders if order.get('option_type') == 'CE'])
        closed_order_pe.extend([order for order in hedge_orders if order.get('option_type') == 'PE'])
        closed_order_ce.extend([order for order in executed_sell_orders if order.get('option_type') == 'CE'])
        closed_order_pe.extend([order for order in executed_sell_orders if order.get('option_type') == 'PE'])
        
        # Update row data
        row['closed_order_ce'] = closed_order_ce
        row['closed_order_pe'] = closed_order_pe
        
        # Clear active positions
        row['main_orders_CE'] = []
        row['main_orders_PE'] = []
        row['hedge_orders'] = []
        row['option_chain_ce'] = []
        row['option_chain_pe'] = []
        
        print_success(f"Moved {len(main_orders_ce + main_orders_pe)} main orders and {len(hedge_orders)} hedge orders to closed positions")
        
        # Step 6: Calculate total PnL
        print_info("Step 5: Calculating total PnL...")
        

        final_pnl = 0.0
        # Calculate PnL from all closed orders
        for order in closed_order_ce + closed_order_pe:
            final_prc = order.get('final_prc')
            qty = order.get('qty')
            transaction_type = order.get('transaction_type')
            if final_prc and qty:
                try:
                    order_value = int(float(final_prc)) * int(qty)
                    if transaction_type == 'B':
                        order_value *= -1
                    final_pnl += order_value                
                except (ValueError, TypeError):
                    print_error(f"Invalid final_prc or qty in order: {final_prc}, {qty}")
        
        # Add to existing realized PnL
        row['pnl_realized'] = 0
        row['pnl_unrealized'] = 0
        row['pnl_total'] = final_pnl
        
        print_success(f"Strategy {strategy_name} closed successfully")
        # Format and display PnL values
        total_pnl_str = print_pnl_amount(final_pnl)
        print(f"{Fore.WHITE}Total PnL     : {total_pnl_str} || ")
        print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
    except Exception as e:
        print_error(f"Error closing {strategy_name} strategy: {str(e)}")
        raise