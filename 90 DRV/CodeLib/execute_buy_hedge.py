from timeit import default_timer
from typing import Dict, Any, List
from .get_symbols import get_hedge_symbols
from .api_orders import execute_basket_buy_orders, update_orders_status
from .order_common import update_order_details, process_orders_with_split
from .display_format import print_success, print_info, print_error, print_highlight

def create_hedge_orders(row: Dict[str, Any]) -> List[Dict[str, Any]]:
    try:
        buy_pe, buy_ce = get_hedge_symbols(row)
        strategy_name = row.get("strategy_name")
        total_quantity = row.get("total_quantity")
        
        if not buy_pe or not buy_ce:
            return []
        
        buy_pe = update_order_details(buy_pe, strategy_name, "HPE", total_quantity, 1.25)
        buy_ce = update_order_details(buy_ce, strategy_name, "HCE", total_quantity, 1.25)

        print_info(f"Hedge - PE: {buy_pe.get('symbol')}, CE: {buy_ce.get('symbol')}, Qty: {total_quantity}")
        return [buy_pe, buy_ce]
        
    except Exception as e:
        print_error(f"Error creating hedge orders: {e}")
        return []

def execute_buy_hedge(api, row: Dict[str, Any]) -> None:
    """Execute buy hedge strategy (buy protective options)."""
    print_highlight("Executing buy hedge strategy")
    
    try:
        print_info("Creating hedge orders...")
        hedge_orders = create_hedge_orders(row)
        
        if not hedge_orders:
            print_error("No hedge orders created")
            return
            
        hedge_orders = process_orders_with_split(hedge_orders, row.get("split_quantity"))
        
        print_info(f"Executing {len(hedge_orders)} hedge buy orders...")
        start_time = default_timer()
        hedge_orders = execute_basket_buy_orders(api, hedge_orders)
        execution_time = default_timer() - start_time
        print_info(f"Hedge execution time: {execution_time:.3f} seconds")

        hedge_orders = update_orders_status(api, hedge_orders)
        
        print_success("Buy hedge strategy executed successfully")
        
    except Exception as e:
        print_error(f"Error executing buy hedge strategy: {e}")
        raise

def manage_buy_hedge(api, row: Dict[str, Any]) -> None:
    """Manage buy hedge strategy (buy protective options)."""
    execute_buy_hedge(api, row)