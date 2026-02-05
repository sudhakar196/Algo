from typing import Dict, Any

def reset_order_components(order: Dict[str, Any]) -> None:
    """
    Reset specific components of orders to None.
    
    This function clears the following order tracking components:
    - last_price: Market price information
    - remarks: Order comments/description 
    - lmt_price: Limit price for the order
    - norenordno: Order number from broker
    - order_status: Current order status
    - final_status: Final execution status
    - final_prc: Final execution price
    - final_rejreason: Rejection reason if any
    
    Args:
        order: Order dictionary to reset components for
    """
    reset_components = [
        'last_price',
        'remarks', 
        'lmt_price',
        'norenordno',
        'order_status',
        'final_status',
        'final_prc',
        'final_rejreason',
        'transaction_type'
    ]
    
    # Reset components for CE buy order
    for component in reset_components:
        order[component] = None


def add_default_components(row):
    """
    Add default fields to a strategy row dict for tracking trade state and logic.
    Modifies the dict in-place and returns it for convenience.
    """
    # Track if trade is closed
    row['trade_closed'] = False
    row['close_today'] = None
    # Number of trades executed
    row['trade_count'] = 0
    # Split quantity
    row['split_quantity'] = None
    # One lot quantity
    row['onelot_quantity'] = None
    # Total quantity
    row['total_quantity'] = None
    # Total hedge quantity
    row['total_hedge_quantity'] = None

    row['spot_price'] = None
    row['exchange'] = None
    row['exchange_fno'] = None

    # Center strike value
    row['straddle_strike'] = None
    row['strikes_gap'] = None
    row['spot_price'] = None
    row['straddle_price'] = None
    row['spot_price_new'] = None
    row['middle_strike'] = None
    row['middle_strike_new'] = None


    # Order tracking lists
    row['main_orders'] = []
    row['main_orders_CE'] = []
    row['main_orders_PE'] = []
    row['main_buy_orders'] = []
    row['hedge_orders'] = []

    row['stoploss_order_ce'] = []
    row['stoploss_order_pe'] = []

    row['rentry_order_ce'] = []
    row['rentry_order_pe'] = []

    row['closed_order_ce'] = []
    row['closed_order_pe'] = []
    row['closed_hedge_orders'] = []

    row['option_chain_ce'] = []
    row['option_chain_pe'] = []


    # PNL tracking
    row['pnl_realized'] = 0.0
    row['pnl_unrealized'] = 0.0
    row['pnl_total'] = 0.0
    row['orders_amount'] = 0.0
    return row
