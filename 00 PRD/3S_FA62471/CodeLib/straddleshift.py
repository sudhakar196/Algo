from timeit import default_timer
from typing import Dict, Any, List

from .api_limits import show_limit
from .constants import SPOT_EXCHANGES
from .option_chain import fetch_option_chain
from .strategy_common import _calculate_trade_quantities, _validate_trade_parameters, fetch_lot_size_info
from .utility_functions import round_to_nearest_strike

from .api_live_price import fetch_spot_price, index_live_price, live_option_quote
from .get_symbols import get_straddle_symbols
from .api_orders import execute_basket_buy_orders, execute_basket_sell_orders, update_orders_status
from .strategy_defaults import reset_order_components
from .order_common import update_order_details, process_orders_with_split, prepare_hedge_orders
from .utility_print import print_amount_indian_style, print_line, print_star, print_strategy, print_success, print_info, print_error, print_highlight
from .strategy_pnl import calculate_order_amounts, calculate_strike_move_pnl

def straddleshift_start(api, row: Dict[str, Any]) -> None:

    try:

        # Validate required parameters
        _validate_trade_parameters(row)

        before_trade = show_limit(api, display=2)

        # Increment trade count
        row['trade_count'] = row.get('trade_count', 0) + 1
        
        # Extract parameters with validation
        index_name = row.get('index_name')
        strategy_num = row.get('strategy_number')
        strategy_name = row.get('strategy_name')
        trade_lot_size = row.get('trade_lot_size')
        straddle_count = row.get('staddle_sell_number', 1)
        row['straddle_count'] = straddle_count
        strategy_display_name = f"{straddle_count}-straddle"

        print_line()     
        print_strategy(f"{strategy_num} | {strategy_name} | {index_name} | Lots : {trade_lot_size} | straddle count: {straddle_count}" )
        
        # Step 1: Fetch spot price
        spot_price = fetch_spot_price(api, index_name)
        row['spot_price'] = spot_price
        row['exchange'] = SPOT_EXCHANGES[index_name.upper()]
        
        # Step 2: Calculate straddle strike price
        # print_header(" STEP 2: CALCULATING STRADDLE STRIKE PRICE ")
        straddle_strike = round_to_nearest_strike(index_name, spot_price)
        row['straddle_strike'] = straddle_strike
        row['middle_strike'] = straddle_strike
        
        # Step 3: Fetch lot size information
        #print_header(" STEP 3: FETCHING LOT SIZE INFORMATION ")
        lot_info = fetch_lot_size_info(api, index_name, straddle_strike, 'CE')
       
        # Calculate quantities
        quantities = _calculate_trade_quantities(trade_lot_size, lot_info['lot_size'], lot_info['freeze_quantity'])
        
        # Update row with lot information
        row.update({
            'onelot_quantity': quantities['onelot_quantity'],
            'split_quantity': quantities['split_quantity'],
            'total_quantity': quantities['total_quantity'],
            'chain_token': lot_info['symbol'],
            'exchange_fno': lot_info['exchange'],
            'close_today' : lot_info['close_today']
        })
       
        # print_highlight("Trading Summary:")
        # print_data("  One Lot Quantity", quantities['onelot_quantity'], Fore.GREEN)
        # print_data("  Total Quantity", quantities['total_quantity'], Fore.GREEN)
        # print_data("  Split Quantity", quantities['split_quantity'], Fore.YELLOW)
        
        # Step 4: Fetch option chain
        # print_header(" Fecting option chain")
        fetch_option_chain(api, row)
        
        # Step 5: Execute strategy
        # print_header(" STEP 5: EXECUTING STRATEGY ")
        # Import locally to avoid circular imports with trade_manage
        

        hedge_orders = []
        straddle_orders = []
        
        if row.get("buy_hedge"):
            # print_info("Preparing hedge orders...")
            hedge_orders = prepare_hedge_orders(row)
            hedge_orders = _execute_orders_and_update_status(api, hedge_orders, row.get("split_quantity"), "buy")

        straddle_desc = f"{straddle_count} straddle" if straddle_count > 1 else "straddle"
        # print_info(f"Creating {straddle_desc} orders...")
        straddle_orders = prepare_straddle_orders(row)
        if straddle_orders:
            print_info(f"Executing {straddle_count} straddle sell orders...")
            straddle_orders = _execute_orders_and_update_status(api, straddle_orders, row.get("split_quantity"), "sell")
        
        print_success(f"{strategy_display_name} strategy executed successfully")

        order_amount, ce_orders, pe_orders = calculate_order_amounts(row, straddle_orders, hedge_orders)
        
        # Sort orders by strike price (ascending)
        ce_orders.sort(key=lambda x: x.get('strike_price'))
        pe_orders.sort(key=lambda x: x.get('strike_price'))

        row['hedge_orders'] = hedge_orders
        row['main_orders_CE'] = ce_orders
        row['main_orders_PE'] = pe_orders
        row['orders_amount'] = order_amount

        print_success(f"Trade initialization completed successfully for {strategy_name} strategy!")
        print_line()
        after_trade = show_limit(api, display=1)
        
        print_info(f"Margin Before Trade Start: {print_amount_indian_style(before_trade)}, After Trade Start: {print_amount_indian_style(after_trade)}")
        print_info(f"Margin Used for {trade_lot_size}: {print_amount_indian_style(before_trade - after_trade)}")
        print_info(f"Margin Used for 1 lot : {print_amount_indian_style(((before_trade - after_trade)/trade_lot_size))}")
        print_star()
        
    except Exception as e:
        print_error(f"Error executing {strategy_display_name} strategy: {e}")
        raise


def straddleshift_adjust(api, row: Dict[str, Any]) -> None:
    """
    Manage straddleshift strategy by monitoring spot price and adjusting straddle strikes.
    
    Args:
        api: Trading API instance
        row: Trading parameters
    """
    strategy_name = row.get('strategy_name')
    middle_strike = row.get('middle_strike')
    strategy_number = row.get('strategy_number')
    strikes_gap = row.get('strikes_gap')
    straddle_shift_gap = row.get('straddle_shift_gap', 1)
    adjust_gap = strikes_gap * straddle_shift_gap
    index_name = row['index_name']
    
    spot_price_new = index_live_price(api, index_name)
    if spot_price_new is None:
        print_error(f"Failed to fetch spot price for {index_name}. Cannot manage {strategy_name}.")
        return

    upper_threshold = middle_strike + adjust_gap
    lower_threshold = middle_strike - adjust_gap

    if spot_price_new >= upper_threshold:
        print_star()
        print_highlight(f"Adjustment for {strategy_number} / {strategy_name}: Spot {spot_price_new} > upper side {upper_threshold}. Shifting middle stike to {upper_threshold}")
        row['middle_strike_new'] = upper_threshold
        moveup_straddle_strike(api, row)
        # Update middle strike once after all moves
        row['middle_strike'] = upper_threshold
        row['trade_count'] = row.get('trade_count', 0) + 1
        print_highlight(f"Completed adjustment for {strategy_number} / {strategy_name}. New middle strike: {row['middle_strike']}")
        print_star()
        
    elif spot_price_new <= lower_threshold:
        print_star()
        print_highlight(f"Adjustment for {strategy_number} / {strategy_name}: Spot {spot_price_new} < lower side {lower_threshold}. Sfifting middle stike to {lower_threshold}")
        row['middle_strike_new'] = lower_threshold
        movedown_straddle_strike(api, row)
         # Update middle strike once after all moves
        row['middle_strike'] = lower_threshold
        row['trade_count'] = row.get('trade_count', 0) + 1
        print_highlight(f"Completed adjustment for {strategy_number} / {strategy_name}. New middle strike: {row['middle_strike']}")
        print_star()

def moveup_straddle_strike(api, row: Dict[str, Any]) -> None:
    """
    Move straddle strike up by buying back existing positions and selling new positions.
    
    Args:
        api: Trading API instance
        row: Trading parameters containing existing positions and option chain data
    """
    try:

        # Number of consecutive straddles to shift (1 or 2)
        steps = int(row.get('straddle_shift_gap', 1))

        for step in range(steps):
            existing_ce = row.get('main_orders_CE', [])
            if not existing_ce:
                print_error("No existing CE positions to move up")
                break

            source_strike = min(o.get('strike_price') for o in existing_ce)
            target_strike = source_strike + (row.get('straddle_count') * row.get('strikes_gap'))

            print_info(f"Step {step+1}/{steps}: moving strike {source_strike} → {target_strike}")
           
            _move_straddle_strike_common(api, row, "up", target_strike)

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

        # Number of consecutive straddles to shift (1 or 2)
        steps = int(row.get('straddle_shift_gap', 1))

        for step in range(steps):
            existing_ce = row.get('main_orders_CE', [])
            if not existing_ce:
                print_error("No existing CE positions to move down")
                break

            source_strike = max(o.get('strike_price') for o in existing_ce)
            target_strike = source_strike - (row.get('straddle_count') * row.get('strikes_gap'))

            print_info(f"Step {step+1}/{steps}: moving strike {source_strike} → {target_strike}")
           
            _move_straddle_strike_common(api, row, "down", target_strike)

    except Exception as e:
        print_error(f"Error in movedown_straddle_strike: {e}")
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
        existing_ce_orders = row.get('main_orders_CE', [])
        existing_pe_orders = row.get('main_orders_PE', [])
        
        if not existing_ce_orders or not existing_pe_orders:
            print_error(f"No existing positions found to move {direction} from")
            return
        
        # Determine source strike based on direction
        source_strike = (min if direction == "up" else max)(
            (order.get('strike_price', float('inf') if direction == "up" else 0) 
            for order in existing_ce_orders)
        )
        
        # print_info(f"Moving {direction} strike: {source_strike} to target: {target_strike}")
        
        # Get orders at source strike
        source_ce_orders = [order for order in existing_ce_orders if order.get('strike_price') == source_strike]
        source_pe_orders = [order for order in existing_pe_orders if order.get('strike_price') == source_strike]
        
        if not source_ce_orders or not source_pe_orders:
            print_error(f"No existing positions found at {direction} strike {source_strike}")
            return
        
        # Find new options at target strike using next() with generator expression
        option_chain_ce = row.get('option_chain_ce', [])
        option_chain_pe = row.get('option_chain_pe', [])
        
        new_ce_option = next((opt for opt in option_chain_ce if opt.get('strike_price') == target_strike), None)
        new_pe_option = next((opt for opt in option_chain_pe if opt.get('strike_price') == target_strike), None)
        
        if not new_ce_option or not new_pe_option:
            print_error(f"New options not found for target strike {target_strike}")
            return
        
        buy_orders = []
        sell_orders = []
        strategy_name = row.get("strategy_name")
        trade_count = row.get('trade_count', 0)
        
        # Process orders efficiently
        # print_info(f"Processing {len(source_ce_orders)} CE & {len(source_pe_orders)} PE positions")
        
        for i, (ce_order, pe_order) in enumerate(zip(source_ce_orders, source_pe_orders), 1):
            ce_buy, ce_sell = _process_order_pair(api, ce_order, new_ce_option, strategy_name, trade_count, i, 'CE')
            pe_buy, pe_sell = _process_order_pair(api, pe_order, new_pe_option, strategy_name, trade_count, i, 'PE')
            
            buy_orders.extend([ce_buy, pe_buy])
            sell_orders.extend([ce_sell, pe_sell])
        
        # Execute buy and sell orders
        buy_orders = _execute_orders_and_update_status(api, buy_orders, row.get("split_quantity"), "buy")
        sell_orders = _execute_orders_and_update_status(api, sell_orders, row.get("split_quantity"), "sell")
        
        # Track closed positions
        new_ce_buy_orders = [order for order in buy_orders if order.get('option_type') == 'CE']
        new_pe_buy_orders = [order for order in buy_orders if order.get('option_type') == 'PE']
        
        # Initialize and extend closed order arrays
        row.setdefault('closed_order_ce', []).extend(source_ce_orders + new_ce_buy_orders)
        row.setdefault('closed_order_pe', []).extend(source_pe_orders + new_pe_buy_orders)
        
        # print_info(f"Tracked {len(source_ce_orders)} CE & {len(source_pe_orders)} PE closed positions")
        
        # Update main orders with remaining orders + new orders
        new_ce_orders = [order for order in sell_orders if order.get('option_type') == 'CE']
        new_pe_orders = [order for order in sell_orders if order.get('option_type') == 'PE']
        
        row['main_orders_CE'] = [o for o in existing_ce_orders if o.get('strike_price') != source_strike] + new_ce_orders
        row['main_orders_PE'] = [o for o in existing_pe_orders if o.get('strike_price') != source_strike] + new_pe_orders
        
        # Sort orders by strike price
        row['main_orders_CE'].sort(key=lambda x: x.get('strike_price'))
        row['main_orders_PE'].sort(key=lambda x: x.get('strike_price'))
        
        # Update order amounts
        row['orders_amount'] = calculate_strike_move_pnl(row, buy_orders, sell_orders)
        
        print_success(f"Successfully moved straddle strike {direction} from {source_strike} to target: {target_strike}")

    except Exception as e:
        print_error(f"Error moving straddle strike {direction}: {e}")
        raise


def prepare_straddle_orders(row: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Create buy and sell orders for straddle strategy."""
    try:
        pe_options, ce_options = get_straddle_symbols(row)
        strategy_name = row.get("strategy_name")
        total_quantity = row.get("total_quantity")
        
        if not pe_options or not ce_options:
            return []
        
        # Use list comprehension for more concise code
        orders = [update_order_details(pe_option, strategy_name, "SPE", total_quantity, 0.7) for pe_option in pe_options]
        orders += [update_order_details(ce_option, strategy_name, "SCE", total_quantity, 0.7) for ce_option in ce_options]

        return orders
    except Exception as e:
        print_error(f"Error creating straddle orders: {e}")
        return []




def _execute_orders_and_update_status(api, orders, split_qty, order_type):
    """
    Execute orders and update their status.
    
    Args:
        api: Trading API instance
        orders: List of orders to execute
        split_qty: Quantity to split orders by
        order_type: "buy" or "sell"
    
    Returns:
        Updated orders with status
    """
    if not orders:
        return orders
    
    orders = process_orders_with_split(orders, split_qty)
    executor = execute_basket_buy_orders if order_type == "buy" else execute_basket_sell_orders
    
    start_time = default_timer()
    orders = executor(api, orders)
    execution_time = default_timer() - start_time
    # print_info(f"{'Buy' if order_type == 'buy' else 'Sell'} execution time: {execution_time:.3f} seconds")
    
    return update_orders_status(api, orders)


def _process_order_pair(api, source_order, new_option, strategy_name, trade_count, position_idx, order_type, buy_slippage=1.25, sell_slippage=0.75):
    """
    Process a single buy/sell order pair for strike movement.
    
    Args:
        api: Trading API instance
        source_order: Existing position order to close
        new_option: New option to sell at new strike
        strategy_name: Strategy name for order labeling
        trade_count: Trade count for order labeling
        position_idx: Position index (1-based)
        order_type: 'CE' or 'PE' for order label
        buy_slippage: Slippage percentage for buy orders (default 1.25)
        sell_slippage: Slippage percentage for sell orders (default 0.75)
    
    Returns:
        Tuple of (buy_order, sell_order)
    """
    # Create buy order to close existing position
    buy_order = source_order.copy()
    reset_order_components(buy_order)
    live_option_quote(api, buy_order)
    qty = source_order.get('qty')
    buy_order = update_order_details(buy_order, strategy_name, f"B{order_type}{trade_count}_{position_idx}", qty, buy_slippage)
    
    # Create sell order for new position
    sell_order_option = new_option.copy()
    reset_order_components(sell_order_option)
    live_option_quote(api, sell_order_option)
    sell_order = update_order_details(sell_order_option, strategy_name, f"S{order_type}{trade_count}_{position_idx}", qty, sell_slippage)
    
    # print_info(f"{order_type} {position_idx}: Buying back {source_order.get('symbol')} & Selling {new_option.get('symbol')} qty: {qty}")
    
    return buy_order, sell_order





