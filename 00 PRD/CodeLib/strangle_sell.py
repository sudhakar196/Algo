from timeit import default_timer
from typing import Dict, Any, List

from .api_limits import show_limit
from .constants import SPOT_EXCHANGES
from .option_chain import fetch_option_chain
from .strategy_common import calculate_trade_quantities, validate_trade_parameters, fetch_lot_size_info
from .utility_functions import round_to_nearest_strike

from .api_live_price import fetch_spot_price, index_live_price, live_option_quote
from .get_symbols import get_straddle_symbols
from .api_orders import execute_basket_buy_orders, execute_basket_sell_orders, update_orders_status
from .strategy_defaults import reset_order_components
from .order_common import update_order_details, process_orders_with_split, prepare_hedge_orders
from .utility_print import print_amount_indian_style, print_line, print_star, print_strategy, print_success, print_info, print_error, print_highlight, print_warning
from .strategy_pnl import calculate_order_amounts, calculate_strike_move_pnl
from .straddleshift import _execute_orders_and_update_status



def strangle_start(row: Dict[str, Any]) -> None:

    try:
        api = row.get('api')

        # Validate required parameters
        validate_trade_parameters(row)

        before_trade = show_limit(api, display=2)

        # Increment trade count
        row['trade_count'] = row.get('trade_count', 0) + 1
        
        # Extract parameters with validation
        index_name = row.get('index_name')
        strategy_num = row.get('strategy_number')
        strategy_name = row.get('strategy_name')
        trade_lot_size = row.get('trade_lot_size')
        strategy_display_name = f"{strategy_num} - {strategy_name}"

        print_line()     
        print_strategy(row)
        
        # Step 1: Fetch spot price (now accepts `row` and updates it)
        spot_price = fetch_spot_price(row)
        
        # Step 2: Calculate straddle strike price
        # print_header(" STEP 2: CALCULATING STRADDLE STRIKE PRICE ")
        round_to_nearest_strike(row)
        
        # Step 3: Fetch lot size information (now accepts `row` and updates it)
        #print_header(" STEP 3: FETCHING LOT SIZE INFORMATION ")
        row['option_type'] = 'CE'
        lot_info = fetch_lot_size_info(row)
       
        # Calculate quantities (now accepts `row` and updates it)
        calculate_trade_quantities(row)
       
        # print_highlight("Trading Summary:")
        # print_data("  One Lot Quantity", quantities['onelot_quantity'], Fore.GREEN)
        # print_data("  Total Quantity", quantities['total_quantity'], Fore.GREEN)
        # print_data("  Split Quantity", quantities['split_quantity'], Fore.YELLOW)
        
        # Step 4: Fetch option chain
        # print_header(" Fecting option chain")
        fetch_option_chain(row)
        
        # Step 5: Execute strategy
        # print_header(" STEP 5: EXECUTING STRATEGY ")
        # Import locally to avoid circular imports with trade_manage
        

        hedge_orders = []
        strangle_orders = []
        
        if row.get("buy_hedge"):
            # print_info("Preparing hedge orders...")
            hedge_orders = prepare_hedge_orders(row)
            hedge_orders = _execute_orders_and_update_status(api, hedge_orders, row.get("split_quantity"), "buy")

        # print_info(f"Creating {straddle_desc} orders...")
        strangle_orders = prepare_strangle_orders(row)
        if strangle_orders:
            print_info(f"Executing strangle sell orders with premium less than {row.get('premium_at')}...")
            strangle_orders = _execute_orders_and_update_status(api, strangle_orders, row.get("split_quantity"), "sell")
            # Create stoploss orders (SL-LMT or Real-time) for the executed strangle sell orders
            

        
        print_success(f"{strategy_display_name} strategy executed successfully")

        order_amount, ce_orders, pe_orders = calculate_order_amounts(row, strangle_orders, hedge_orders)
        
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

def strangle_adjust(row: Dict[str, Any]) -> None:
    # Implementation for adjusting a strangle strategy trade
    pass  # Replace with actual implementation



def prepare_strangle_orders(row: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Create sell orders for strangle strategy by selecting PE and CE options with premium <= premium_at.
    
    Identifies the first available PE option (in reverse strike order) and CE option where 
    last_price (premium) is less than or equal to premium_at threshold, then creates sell orders 
    for these two options.
    
    Args:
        row: Dictionary containing option chain data, premium_at threshold, and strategy details
        
    Returns:
        List of sell orders (max 2 orders: one PE and one CE) for strangle strategy
    """
    try:
        # Get option chains from row
        option_chain_pe = row.get('option_chain_pe', [])
        option_chain_ce = row.get('option_chain_ce', [])
        
        if not option_chain_pe or not option_chain_ce:
            return []
        
        # Get configuration parameters
        strategy_name = row.get("strategy_name")
        total_quantity = row.get("total_quantity")
        premium_at = row.get("premium_at")
        
        if not strategy_name or not total_quantity or premium_at is None:
            return []
        
        # Filter PE options: keep only those with last_price < premium_at, then reverse (highest strikes first)
        temp_option_chain_pe = list(reversed([option for option in option_chain_pe if option.get('last_price', 0) < premium_at]))
        
        # Get first PE option from the reversed list, or fall back to last record if not found
        pe_option = temp_option_chain_pe[0] if temp_option_chain_pe else (list(reversed(option_chain_pe))[-1] if option_chain_pe else None)
        
        # Filter CE options: keep only those with last_price < premium_at (already in ascending strike order)
        temp_option_chain_ce = [option for option in option_chain_ce if option.get('last_price', 0) < premium_at]
        
        # Get first CE option from the list, or fall back to last record if not found
        ce_option = temp_option_chain_ce[0] if temp_option_chain_ce else (option_chain_ce[-1] if option_chain_ce else None)
        
        if not pe_option or not ce_option:
            print_warning(f"No options found with premium less than or equal to {premium_at}")
            return []
        
        # Create sell orders for the single PE and CE options
        orders = [
            update_order_details(pe_option, strategy_name, "SPE", total_quantity, 0.7),
            update_order_details(ce_option, strategy_name, "SCE", total_quantity, 0.7)
        ]
        
        return orders
        
    except Exception as e:
        print_error(f"Error creating strangle orders: {e}")
        return []