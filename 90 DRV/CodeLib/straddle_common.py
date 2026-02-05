from timeit import default_timer
from typing import Dict, Any, List

from .api_live_price import live_option_quote
from .get_symbols import get_hedge_symbols, get_straddle_symbols
from .api_orders import execute_basket_buy_orders, execute_basket_sell_orders, update_orders_status
from .strategy_defaults import reset_order_components
from .order_common import update_order_details, process_orders_with_split
from .display_format import print_success, print_info, print_error, print_highlight
from .strategy_pnl import calculate_order_amounts
from .strategy_pnl import calculate_strike_move_pnl
def prepare_hedge_orders(row: Dict[str, Any]) -> List[Dict[str, Any]]:
    try:
        buy_pe, buy_ce = get_hedge_symbols(row)
        straddle_count = row.get('straddle_count')
        hedge_qty = row.get("total_quantity") * straddle_count
        strategy_name = row.get("strategy_name")
        
        if not buy_pe or not buy_ce:
            return []
        
        buy_pe = update_order_details(buy_pe, strategy_name, "HPE", hedge_qty, 1.25)
        buy_ce = update_order_details(buy_ce, strategy_name, "HCE", hedge_qty, 1.25)

        print_info(f"Hedge - PE: {buy_pe.get('symbol')}, CE: {buy_ce.get('symbol')}, Qty: {hedge_qty}")
        return [buy_pe, buy_ce]
        
    except Exception as e:
        print_error(f"Error creating hedge orders: {e}")
        return []


def prepare_straddle_orders(row: Dict[str, Any]) -> List[Dict[str, Any]]:
    try:
        pe_options, ce_options = get_straddle_symbols(row)
        strategy_name = row.get("strategy_name")
        total_quantity = row.get("total_quantity")
        
        if not pe_options or not ce_options:
            return []
        
        orders = []
        for pe_option in pe_options:
            orders.append(update_order_details(pe_option, strategy_name, "SPE", total_quantity, 0.75))

        for ce_option in ce_options:
            orders.append(update_order_details(ce_option, strategy_name, "SCE", total_quantity, 0.75))

        return orders
        
    except Exception as e:
        print_error(f"Error creating straddle orders: {e}")
        return []


def execute_straddle_strategy(api, row: Dict[str, Any], straddle_count: int, strategy_display_name: str) -> None:
    """
    Common straddle execution logic for all straddle strategies.
    
    Args:
        api: Trading API instance
        row: Trading parameters
        straddle_count: Number of straddles (1 for STRADDLE, 3 for 3STRADDLE, 7 for 7STRADDLE)
        strategy_display_name: Display name for logging
    """
    row['straddle_count'] = straddle_count
    print_highlight(f"Executing {strategy_display_name} strategy with strategy number {row['strategy_number']} and {straddle_count} straddles")
    
    try:
        hedge_orders = []
        straddle_orders = []
        
        if row.get("buy_hedge"):
            print_info("Preparing hedge orders...")
            hedge_orders = prepare_hedge_orders(row)
            if hedge_orders:
                hedge_orders = process_orders_with_split(hedge_orders, row.get("split_quantity"))
                
                start_time = default_timer()
                hedge_orders = execute_basket_buy_orders(api, hedge_orders)
                execution_time = default_timer() - start_time
                print_info(f"Hedge execution time: {execution_time:.3f} seconds")

        straddle_desc = f"{straddle_count} straddle" if straddle_count > 1 else "straddle"
        print_info(f"Creating {straddle_desc} orders...")
        straddle_orders = prepare_straddle_orders(row)
        if straddle_orders:
            straddle_orders = process_orders_with_split(straddle_orders, row.get("split_quantity"))

            print_info(f"Executing {straddle_count} straddle sell orders...")
            start_time = default_timer()
            straddle_orders = execute_basket_sell_orders(api, straddle_orders)
            execution_time = default_timer() - start_time
            print_info(f"Straddle execution time: {execution_time:.3f} seconds")

        if hedge_orders:
            hedge_orders = update_orders_status(api, hedge_orders)
        if straddle_orders:
            straddle_orders = update_orders_status(api, straddle_orders)
        
        print_success(f"{strategy_display_name} strategy executed successfully")

        # Calculate order amounts and categorize orders by type
        order_amount, ce_orders, pe_orders = calculate_order_amounts(row, straddle_orders, hedge_orders)
        
        # Sort by strike_price (ascending order)
        ce_orders.sort(key=lambda x: x.get('strike_price'))
        pe_orders.sort(key=lambda x: x.get('strike_price'))

        row['hedge_orders'] = hedge_orders
        row['main_orders_CE'] = ce_orders
        row['main_orders_PE'] = pe_orders
        row['orders_amount'] = order_amount

    except Exception as e:
        print_error(f"Error executing {strategy_display_name} strategy: {e}")
        raise


def _move_straddle_strike_common(api, row: Dict[str, Any], direction: str, target_strike: int) -> None:
    """
    Common function to move straddle strikes up or down.
    
    Args:
        api: Trading API instance
        row: Trading parameters containing existing positions and option chain data
        direction: "up" or "down" to indicate move direction
        target_strike: The strike price to move to
    """
    try:
        # Get existing positions
        existing_ce_orders = row.get('main_orders_CE', [])
        existing_pe_orders = row.get('main_orders_PE', [])
        
        if not existing_ce_orders or not existing_pe_orders:
            print_error(f"No existing positions found to move {direction} from")
            return
        
        # Determine source strike based on direction
        if direction == "up":
            source_strike = min(order.get('strike_price', float('inf')) for order in existing_ce_orders)
        else:  # direction == "down"
            source_strike = max(order.get('strike_price', 0) for order in existing_ce_orders)
        
        print_info(f"Moving from {direction} strike: {source_strike} to target: {target_strike}")
        
        # Get orders at source strike
        source_ce_orders = [order for order in existing_ce_orders if order.get('strike_price') == source_strike]
        source_pe_orders = [order for order in existing_pe_orders if order.get('strike_price') == source_strike]
        
        if not source_ce_orders or not source_pe_orders:
            print_error(f"No existing positions found at {direction} strike {source_strike}")
            return
        
        # Find new options at target strike
        option_chain_ce = row.get('option_chain_ce', [])
        option_chain_pe = row.get('option_chain_pe', [])
        
        new_ce_option = None
        new_pe_option = None
        
        for option in option_chain_ce:
            if option.get('strike_price') == target_strike:
                new_ce_option = option
                break
                
        for option in option_chain_pe:
            if option.get('strike_price') == target_strike:
                new_pe_option = option
                break
        
        if not new_ce_option or not new_pe_option:
            print_error(f"New options not found for target strike {target_strike}")
            return
        
        # Process orders
        buy_orders = []
        sell_orders = []
        strategy_name = row.get("strategy_name")
        trade_count = row.get('trade_count', 0)
        
        # Process CE orders
        print_info(f"Processing {len(source_ce_orders)} CE positions at strike {source_strike}")
        for i, ce_order in enumerate(source_ce_orders):
            # Create buy order to close existing position
            ce_buy_order = ce_order.copy()
            reset_order_components(ce_buy_order)
            live_option_quote(api, ce_buy_order)
            qty = ce_order.get('qty')
            ce_buy_order = update_order_details(ce_buy_order, strategy_name, f"BCE{trade_count}_{i+1}", qty, 1.25)
            buy_orders.append(ce_buy_order)
            
            # Create corresponding sell order for new position at target strike
            new_ce_option_copy = new_ce_option.copy()
            reset_order_components(new_ce_option_copy)
            live_option_quote(api, new_ce_option_copy)
            new_ce_order = update_order_details(new_ce_option_copy, strategy_name, f"SCE{trade_count}_{i+1}", qty, 0.75)
            sell_orders.append(new_ce_order)
            
            print_info(f"CE {i+1}: Buying back {ce_order.get('symbol')} & Selling {new_ce_option.get('symbol')} qty: {qty}")
        
        # Process PE orders
        print_info(f"Processing {len(source_pe_orders)} PE positions at strike {source_strike}")
        for i, pe_order in enumerate(source_pe_orders):
            # Create buy order to close existing position
            pe_buy_order = pe_order.copy()
            reset_order_components(pe_buy_order)
            live_option_quote(api, pe_buy_order)
            qty = pe_order.get('qty')
            pe_buy_order = update_order_details(pe_buy_order, strategy_name, f"BPE{trade_count}_{i+1}", qty, 1.25)
            buy_orders.append(pe_buy_order)
            
            # Create corresponding sell order for new position at target strike
            new_pe_option_copy = new_pe_option.copy()
            reset_order_components(new_pe_option_copy)
            live_option_quote(api, new_pe_option_copy)
            new_pe_order = update_order_details(new_pe_option_copy, strategy_name, f"SPE{trade_count}_{i+1}", qty, 0.75)
            sell_orders.append(new_pe_order)
            
            print_info(f"PE {i+1}: Buying back {pe_order.get('symbol')} & Selling {new_pe_option.get('symbol')} qty: {qty}")
        
        # Execute orders
        if buy_orders:
            buy_orders = process_orders_with_split(buy_orders, row.get("split_quantity"))
            start_time = default_timer()
            buy_orders = execute_basket_buy_orders(api, buy_orders)
            execution_time = default_timer() - start_time
            print_info(f"Position closing execution time: {execution_time:.3f} seconds")
        
        if sell_orders:
            sell_orders = process_orders_with_split(sell_orders, row.get("split_quantity"))
            start_time = default_timer()
            sell_orders = execute_basket_sell_orders(api, sell_orders)
            execution_time = default_timer() - start_time
            print_info(f"New position execution time: {execution_time:.3f} seconds")
        
        # Update order status
        if buy_orders:
            buy_orders = update_orders_status(api, buy_orders)
        if sell_orders:
            sell_orders = update_orders_status(api, sell_orders)
        
        # Track closed positions
        old_ce_sell_orders = source_ce_orders
        old_pe_sell_orders = source_pe_orders
        new_ce_buy_orders = [order for order in buy_orders if order.get('option_type') == 'CE']
        new_pe_buy_orders = [order for order in buy_orders if order.get('option_type') == 'PE']
        
        # Initialize closed_order arrays if they don't exist
        if 'closed_order_ce' not in row:
            row['closed_order_ce'] = []
        if 'closed_order_pe' not in row:    
            row['closed_order_pe'] = []
            
        # Add both old sell orders and new buy orders to tracking arrays
        row['closed_order_ce'].extend(old_ce_sell_orders)
        row['closed_order_ce'].extend(new_ce_buy_orders)
        row['closed_order_pe'].extend(old_pe_sell_orders)
        row['closed_order_pe'].extend(new_pe_buy_orders)
        
        print_info(f"Moved {len(old_ce_sell_orders)} old CE sells + {len(new_ce_buy_orders)} new CE buys to closed CE positions")
        print_info(f"Moved {len(old_pe_sell_orders)} old PE sells + {len(new_pe_buy_orders)} new PE buys to closed PE positions")
        
        # Update main_orders
        remaining_ce_orders = [order for order in existing_ce_orders if order.get('strike_price') != source_strike]
        remaining_pe_orders = [order for order in existing_pe_orders if order.get('strike_price') != source_strike]
        
        new_ce_orders = [order for order in sell_orders if order.get('option_type') == 'CE']
        new_pe_orders = [order for order in sell_orders if order.get('option_type') == 'PE']
        
        row['main_orders_CE'] = remaining_ce_orders + new_ce_orders
        row['main_orders_PE'] = remaining_pe_orders + new_pe_orders
        
        # Calculate realized PnL

        row['orders_amount'] = calculate_strike_move_pnl(row, buy_orders, sell_orders)
        
        # Sort orders by strike price
        row['main_orders_CE'].sort(key=lambda x: x.get('strike_price'))
        row['main_orders_PE'].sort(key=lambda x: x.get('strike_price'))

        print_success(f"Successfully moved straddle strike {direction} from {source_strike} to target: {target_strike}")

    except Exception as e:
        print_error(f"Error moving straddle strike {direction}: {e}")
        raise


def moveup_straddle_strike(api, row: Dict[str, Any]) -> None:
    """
    Move straddle strike up by buying back existing positions and selling new positions.
    
    Args:
        api: Trading API instance
        row: Trading parameters containing existing positions and option chain data
    """
    try:
        middle_strike = row.get('middle_strike')
        middle_strike_new = row.get('middle_strike_new')
        print_highlight(f"Moving middle strike up from {middle_strike} to {middle_strike_new}")
        
        bottom_strike = middle_strike - (3 * row.get('strikes_gap'))
        up_straddle_strike = bottom_strike + (row.get('straddle_count') * row.get('strikes_gap'))
        
        row['trade_count'] = row.get('trade_count', 0) + 1
        
        _move_straddle_strike_common(api, row, "up", up_straddle_strike)

        row['middle_strike'] = middle_strike_new

        print_highlight(f"Middle strike up from {middle_strike} to {middle_strike_new}")
        
    except Exception as e:
        print_error(f"Error in moveup_straddle_strike: {e}")
        raise


def movedown_straddle_strike(api, row: Dict[str, Any]) -> None:
    """
    Move straddle strike down by buying back existing positions and selling new positions.
    
    Args:
        api: Trading API instance
        row: Trading parameters containing existing positions and option chain data
    """
    try:
        middle_strike = row.get('middle_strike')
        middle_strike_new = row.get('middle_strike_new')
        print_highlight(f"Moving middle strike down from {middle_strike} to {middle_strike_new}")
        
        top_strike = middle_strike + (3 * row.get('strikes_gap'))
        down_straddle_strike = top_strike - (row.get('straddle_count') * row.get('strikes_gap'))
        
        row['trade_count'] = row.get('trade_count', 0) + 1
        
        _move_straddle_strike_common(api, row, "down", down_straddle_strike)
        
        row['middle_strike'] = middle_strike_new
        print_highlight(f"Middle strike down from {middle_strike} to {middle_strike_new}")
        
    except Exception as e:
        print_error(f"Error in movedown_straddle_strike: {e}")
        raise