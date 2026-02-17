from typing import Dict, Any, List
import math
from .utility_functions import safe_to_float, safe_to_int
from .api_live_price import live_option_quote
from .get_symbols import get_hedge_symbols
from .utility_print import print_info, print_error

def reset_order_components(order: Dict[str, Any]) -> Dict[str, Any]:

    """Reset order components to default values"""
    order.update({
        "remarks": "",
        "lmt_price": 0.0,
        "norenordno": "",
        "order_status": "",
        "transaction_type": "",
        "final_status": "",
        "final_prc": 0.0,
        "final_rejreason": ""
    })
    return order

def create_order_price(last_price: float, multiplier: float) -> float:
    """
    Create order price with multiplier and specific rounding rules.
    
    Rules:
    - If multiplier >= 1: round up to higher integer
    - If multiplier < 1: round down to lowest integer
    - If final value < 0.05: set to 0.05 as minimum price
    - Final value limited to 2 decimals with last digit as 0 or 5
    """
    calculated_price = last_price * multiplier
    
    if multiplier >= 1:
        # Round up to higher integer
        final_price = math.ceil(calculated_price)
    else:
        # Round down to lowest integer  
        final_price = math.floor(calculated_price)
    
    # Ensure minimum price of 0.05
    if final_price < 0.05:
        final_price = 0.05
    
    # Round to 2 decimals and ensure last digit is 0 or 5
    final_price = round(final_price, 2)
    
    # Get the second decimal place (hundredths)
    hundredths = int((final_price * 100) % 10)
    
    # Adjust to nearest 0 or 5
    if hundredths < 2.5:
        adjustment = -hundredths
    elif hundredths < 7.5:
        adjustment = 5 - hundredths
    else:
        adjustment = 10 - hundredths
    
    final_price = round(final_price + (adjustment * 0.01), 2)
    
    # Ensure we don't go below minimum after adjustment
    if final_price < 0.05:
        final_price = 0.05
        
    return final_price

def update_order_details(order: Dict[str, Any], strategy_name: str, order_type: str, qty: int, price_multiplier: float) -> Dict[str, Any]:
    """Update order with common details"""
    order.update({
        "remarks": f"{strategy_name}_{order_type}",
        "qty": qty,
        "lmt_price": create_order_price(order.get("last_price"), price_multiplier)
    })
    return order

def process_orders_with_split(orders: List[Dict[str, Any]], split_quantity: int = None) -> List[Dict[str, Any]]:
    """Process orders with optional splitting"""
    if not orders:
        return []
    
    if split_quantity:
        from .api_orders import split_orders_by_quantity
        return split_orders_by_quantity(orders, split_quantity)
    
    return orders


def prepare_hedge_orders(row: Dict[str, Any]) -> List[Dict[str, Any]]:
    try:
        buy_pe, buy_ce = get_hedge_symbols(row)
        straddle_count = row.get('staddle_sell_number')
        if not straddle_count or straddle_count < 1:
            straddle_count = 1
            
        hedge_qty = row.get('total_quantity') * straddle_count
        strategy_name = row.get('strategy_name')
        
        if not buy_pe or not buy_ce:
            return []
        
        buy_pe = update_order_details(buy_pe, strategy_name, "HPE", hedge_qty, 1.3)
        buy_ce = update_order_details(buy_ce, strategy_name, "HCE", hedge_qty, 1.3)

        # print_info(f"Hedge - PE: {buy_pe.get('symbol')}, CE: {buy_ce.get('symbol')}, Qty: {hedge_qty}")
        return [buy_pe, buy_ce]
        
    except Exception as e:
        print_error(f"Error creating hedge orders: {e}")
        return []

def prepare_sl_orders(row: Dict[str, Any]) -> List[Dict[str, Any]]:
    try:
        buy_pe, buy_ce = get_hedge_symbols(row)
        straddle_count = row.get('staddle_sell_number')
        if not straddle_count or straddle_count < 1:
            straddle_count = 1
            
        hedge_qty = row.get('total_quantity') * straddle_count
        strategy_name = row.get('strategy_name')
        
        if not buy_pe or not buy_ce:
            return []
        
        buy_pe = update_order_details(buy_pe, strategy_name, "HPE", hedge_qty, 1.3)
        buy_ce = update_order_details(buy_ce, strategy_name, "HCE", hedge_qty, 1.3)

        # print_info(f"Hedge - PE: {buy_pe.get('symbol')}, CE: {buy_ce.get('symbol')}, Qty: {hedge_qty}")
        return [buy_pe, buy_ce]
        
    except Exception as e:
        print_error(f"Error creating hedge orders: {e}")


