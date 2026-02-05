from timeit import default_timer
from typing import Dict, Any, List, Optional, Tuple
from .get_symbols import get_hedge_symbols
from .api_orders import execute_basket_buy_orders, execute_basket_sell_orders, update_orders_status
from .order_common import update_order_details, process_orders_with_split
from .display_format import print_success, print_info, print_error, print_highlight

def get_strangle_symbols(row: Dict[str, Any]) -> Tuple[Optional[Dict], Optional[Dict]]:
    """
    Returns strangle symbols based on sell_premium_at.
    If no option meets the premium criteria, returns the last record from each chain.
    """
    if 'option_chain_pe' not in row or 'option_chain_ce' not in row:
        return None, None
    
    sell_premium_at = row.get('sell_premium_at')
    option_chain_pe = row['option_chain_pe']
    option_chain_ce = row['option_chain_ce']
    
    if not option_chain_pe or not option_chain_ce or not sell_premium_at:
        return None, None
    
    # Find PE with price <= sell_premium_at
    pe_strangle = None
    last_pe_option = None
    for option in reversed(option_chain_pe):
        last_pe_option = option
        option_price = option.get('last_price')
        
        if option_price <= sell_premium_at:
            pe_strangle = option
            break
    
    # If no PE meets criteria, use last record
    if pe_strangle is None:
        pe_strangle = last_pe_option
    
    # Find CE with price <= sell_premium_at
    ce_strangle = None
    last_ce_option = None
    for option in option_chain_ce:
        last_ce_option = option
        option_price = option.get('last_price')
        
        if option_price <= sell_premium_at:
            ce_strangle = option
            break
    
    # If no CE meets criteria, use last record
    if ce_strangle is None:
        ce_strangle = last_ce_option
    
    return pe_strangle, ce_strangle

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

def create_strangle_orders(row: Dict[str, Any]) -> List[Dict[str, Any]]:
    try:
        pe_strangle, ce_strangle = get_strangle_symbols(row)
        strategy_name = row.get("strategy_name")
        total_quantity = row.get("total_quantity")
        
        if not pe_strangle or not ce_strangle:
            return []
        
        orders = []
        pe_order = update_order_details(pe_strangle, strategy_name, "SPE", total_quantity, 0.75)
        ce_order = update_order_details(ce_strangle, strategy_name, "SCE", total_quantity, 0.75)
        
        orders.append(pe_order)
        orders.append(ce_order)

        print_info(f"Strangle - PE: {pe_strangle.get('symbol')}, CE: {ce_strangle.get('symbol')}, Qty: {total_quantity}")
        return orders
        
    except Exception as e:
        print_error(f"Error creating strangle orders: {e}")
        return []

def execute_strangle(api, row: Dict[str, Any]) -> None:
    """Execute strangle strategy (sell OTM PE and CE based on sell_premium_at)."""
    print_highlight("Executing strangle strategy")
    
    try:
        hedge_orders = []
        strangle_orders = []
        
        if row.get("buy_hedge"):
            print_info("Creating hedge orders...")
            hedge_orders = create_hedge_orders(row)
            if hedge_orders:
                hedge_orders = process_orders_with_split(hedge_orders, row.get("split_quantity"))
                
                start_time = default_timer()
                hedge_orders = execute_basket_buy_orders(api, hedge_orders)
                execution_time = default_timer() - start_time
                print_info(f"Hedge execution time: {execution_time:.3f} seconds")

        print_info("Creating strangle orders...")
        strangle_orders = create_strangle_orders(row)
        if strangle_orders:
            strangle_orders = process_orders_with_split(strangle_orders, row.get("split_quantity"))

            print_info(f"Executing {len(strangle_orders)} strangle sell orders...")
            start_time = default_timer()
            strangle_orders = execute_basket_sell_orders(api, strangle_orders)
            execution_time = default_timer() - start_time
            print_info(f"Strangle execution time: {execution_time:.3f} seconds")

        if hedge_orders:
            hedge_orders = update_orders_status(api, hedge_orders)
        if strangle_orders:
            strangle_orders = update_orders_status(api, strangle_orders)
        
        print_success("Strangle strategy executed successfully")
        
        row['hedge_orders'] = hedge_orders
        row['main_orders'] = strangle_orders

    except Exception as e:
        print_error(f"Error executing strangle strategy: {e}")
        raise

def manage_strangle(api, row: Dict[str, Any]) -> None:
    """Manage strangle strategy (sell OTM PE and CE based on sell_premium_at)."""
    print_highlight("Managing strangle strategy")
    
    try:
        hedge_orders = []
        strangle_orders = []
        
        if row.get("buy_hedge"):
            print_info("Creating hedge orders...")
            hedge_orders = create_hedge_orders(row)
            if hedge_orders:
                hedge_orders = process_orders_with_split(hedge_orders, row.get("split_quantity"))
                
                start_time = default_timer()
                hedge_orders = execute_basket_buy_orders(api, hedge_orders)
                execution_time = default_timer() - start_time
                print_info(f"Hedge execution time: {execution_time:.3f} seconds")

        print_info("Creating strangle orders...")
        strangle_orders = create_strangle_orders(row)
        if strangle_orders:
            strangle_orders = process_orders_with_split(strangle_orders, row.get("split_quantity"))

            print_info(f"Executing {len(strangle_orders)} strangle sell orders...")
            start_time = default_timer()
            strangle_orders = execute_basket_sell_orders(api, strangle_orders)
            execution_time = default_timer() - start_time
            print_info(f"Strangle execution time: {execution_time:.3f} seconds")

        if hedge_orders:
            hedge_orders = update_orders_status(api, hedge_orders)
        if strangle_orders:
            strangle_orders = update_orders_status(api, strangle_orders)
        
        print_success("Strangle strategy managed successfully")
        
        row['hedge_orders'] = hedge_orders
        row['main_orders'] = strangle_orders

    except Exception as e:
        print_error(f"Error executing strangle strategy: {e}")
        raise