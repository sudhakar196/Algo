from datetime import datetime
from typing import Dict, Any
from colorama import Fore, Style
from timeit import default_timer

from .strategy_pnl import print_pnl_amount
from .api_live_price import live_option_quote
from .strategy_defaults import reset_order_components
from .order_common import update_order_details
from .api_orders import cancel_basket_orders, execute_basket_buy_orders, execute_basket_sell_orders, update_orders_status
from .utility_print import print_line, print_star, print_success, print_info, print_warning, print_error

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
                # print_star()
                # print(Fore.LIGHTCYAN_EX + f"Closing trade.. {row.get('strategy_number')} | {end_time_obj}" + Style.RESET_ALL)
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
        main_orders = row.get('main_orders_CE', []) + row.get('main_orders_PE', []) + row.get('main_buy_orders', [])
        stoploss_order = row.get('stoploss_order', [])
        rentry_order = row.get('rentry_order', [])
        
        # Check if all order lists are empty
        if not main_orders and not stoploss_order and not rentry_order:
            # Update trade_closed flag to True
            row['trade_closed'] = True 
            strategy_num = row.get('strategy_number', 'Unknown')
            print_star()
            print(Fore.LIGHTCYAN_EX + f"Trade marked as closed => All main orders closed for strategy_number {strategy_num}" + Style.RESET_ALL)         
            return True   
        return False
        
    except Exception as e:
        strategy_num = row.get('strategy_number', 'Unknown')
        print(f"Error checking trade closure for strategy {strategy_num}: {e}")
        return False


def _build_orders(row, orders, strategy_name, trade_count, id_prefix, price_multiplier):
    api = row.get('api')
    out = []
    for i, src in enumerate(orders):
        o = src.copy()
        reset_order_components(o)
        live_option_quote(api, o)
        qty = o.get('qty')
        o = update_order_details(o, strategy_name, f"{id_prefix}{trade_count}_{i+1}", qty, price_multiplier)
        out.append(o)
    return out


def _move_to_closed_lists(closed_ce, closed_pe, main_ce, main_pe, hedge_orders, main_buy_orders, executed_buy_orders, executed_sell_orders):
    ce_close_orders = [order for order in executed_buy_orders if order.get('option_type') == 'CE']
    pe_close_orders = [order for order in executed_buy_orders if order.get('option_type') == 'PE']

    closed_ce.extend(main_ce)
    closed_pe.extend(main_pe)

    closed_ce.extend(ce_close_orders)
    closed_pe.extend(pe_close_orders)

    closed_ce.extend([o for o in hedge_orders if o.get('option_type') == 'CE'])
    closed_pe.extend([o for o in hedge_orders if o.get('option_type') == 'PE'])

    closed_ce.extend([o for o in main_buy_orders if o.get('option_type') == 'CE'])
    closed_pe.extend([o for o in main_buy_orders if o.get('option_type') == 'PE'])

    closed_ce.extend([o for o in executed_sell_orders if o.get('option_type') == 'CE'])
    closed_pe.extend([o for o in executed_sell_orders if o.get('option_type') == 'PE'])

    return closed_ce, closed_pe


def _calculate_final_pnl(closed_orders):
    total = 0.0
    for order in closed_orders:
        final_prc = order.get('final_prc')
        qty = order.get('qty')
        transaction_type = order.get('transaction_type')
        if final_prc and qty:
            try:
                order_value = float(final_prc) * int(qty)
                if transaction_type == 'B':
                    order_value *= -1
                total += order_value
            except (ValueError, TypeError):
                print_error(f"Invalid final_prc or qty in order: {final_prc}, {qty}")
    return total

def trade_close(row: Dict[str, Any]) -> None:
    strategy_name = row.get('strategy_name')
    if not strategy_name:
        raise ValueError("Strategy name is required in row data")

    # Safe defaults
    main_orders_ce = row.get('main_orders_CE', []) or []
    main_orders_pe = row.get('main_orders_PE', []) or []
    main_buy_orders = row.get('main_buy_orders', []) or []
    hedge_orders = row.get('hedge_orders', []) or []
    stoploss_order_ce = row.get('stoploss_order_ce', []) or []
    stoploss_order_pe = row.get('stoploss_order_pe', []) or []
    rentry_order_ce = row.get('rentry_order_ce', []) or []
    rentry_order_pe = row.get('rentry_order_pe', []) or []
    closed_order_ce = list(row.get('closed_order_ce', []) or [])
    closed_order_pe = list(row.get('closed_order_pe', []) or [])

    trade_count = int(row.get('trade_count', 0)) + 1

    try:
        api = row.get('api')
        # Cancel stoploss and re-entry orders
        all_cancel_orders = stoploss_order_ce + stoploss_order_pe + rentry_order_ce + rentry_order_pe
        if all_cancel_orders:
            cancel_basket_orders(api, all_cancel_orders)
            print_success(f"Cancelled {len(all_cancel_orders)} stoploss and re-entry orders")

        row['stoploss_order_ce'] = []
        row['stoploss_order_pe'] = []
        row['rentry_order_ce'] = []
        row['rentry_order_pe'] = []

        # Build buy orders to close short positions
        buy_orders = []
        buy_orders.extend(_build_orders(row, main_orders_ce, strategy_name, trade_count, 'BCE', 1.25))
        buy_orders.extend(_build_orders(row, main_orders_pe, strategy_name, trade_count, 'BPE', 1.25))

        executed_buy_orders = []
        if buy_orders:
            start_time = default_timer()
            executed_buy_orders = execute_basket_buy_orders(api, buy_orders)
            print_info(f"Main orders closing execution time: {default_timer() - start_time:.3f} seconds")

        # Build sell orders to close long positions
        sell_orders = []
        sell_orders.extend(_build_orders(row, hedge_orders, strategy_name, trade_count, 'SBUY', 0.75))
        sell_orders.extend(_build_orders(row, main_buy_orders, strategy_name, trade_count, 'SBUY', 0.75))

        executed_sell_orders = []
        if sell_orders:
            start_time = default_timer()
            executed_sell_orders = execute_basket_sell_orders(api, sell_orders)
            # print_info(f"Hedge orders closing execution time: {default_timer() - start_time:.3f} seconds")

        if executed_buy_orders:
            executed_buy_orders = update_orders_status(api, executed_buy_orders)
        if executed_sell_orders:
            executed_sell_orders = update_orders_status(api, executed_sell_orders)

        # Move orders to closed lists
        closed_order_ce, closed_order_pe = _move_to_closed_lists(
            closed_order_ce, closed_order_pe,
            main_orders_ce, main_orders_pe,
            hedge_orders, main_buy_orders,
            executed_buy_orders or [], executed_sell_orders or []
        )

        row['closed_order_ce'] = closed_order_ce
        row['closed_order_pe'] = closed_order_pe

        # Clear active positions
        row['main_orders_CE'] = []
        row['main_orders_PE'] = []
        row['hedge_orders'] = []
        row['main_buy_orders'] = []
        row['option_chain_ce'] = []
        row['option_chain_pe'] = []

        print_line()

        # Calculate total PnL
        # print_info("Step 5: Calculating total PnL...")
        final_pnl = _calculate_final_pnl(closed_order_ce + closed_order_pe)

        row['pnl_realized'] = 0
        row['pnl_unrealized'] = 0
        row['pnl_total'] = final_pnl

        total_pnl_str = print_pnl_amount(final_pnl)
        print_success(f"Strategy {strategy_name} closed successfully")
        print(f"{Fore.WHITE}Total PnL     : {total_pnl_str}{Style.RESET_ALL}")
        print_star()
    except Exception as e:
        print_error(f"Error closing {strategy_name} strategy: {str(e)}")
        raise