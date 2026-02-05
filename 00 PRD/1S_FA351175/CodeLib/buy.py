from typing import Dict, Any, List

from .get_symbols import get_hedge_symbols
from .api_limits import show_limit
from .api_live_price import fetch_spot_price
from .constants import SPOT_EXCHANGES
from .option_chain import fetch_option_chain
from .order_common import prepare_hedge_orders, update_order_details
from .straddleshift import _execute_orders_and_update_status
from .strategy_common import _calculate_trade_quantities, fetch_lot_size_info
from .utility_functions import round_to_nearest_strike
from .utility_print import print_amount_indian_style, print_error, print_info, print_line, print_star, print_strategy, print_success
from .utility_functions import safe_to_float, safe_to_int

def buy_start(api, row: Dict[str, Any]) -> None:

    before_trade = show_limit(api, display=2)
    row['trade_count'] = row.get('trade_count', 0) + 1
    index_name = row.get('index_name')
    strategy_num = row.get('strategy_number')
    strategy_name = row.get('strategy_name')
    trade_lot_size = row.get('trade_lot_size')
    buy_premium = row.get('premium_at')
    print_line()     
    print_strategy(f"{strategy_num} | {strategy_name} | {index_name} | Lots : {trade_lot_size} | Buy Premium : {buy_premium}" )
    

    spot_price = fetch_spot_price(api, index_name)
    row['spot_price'] = spot_price
    row['exchange'] = SPOT_EXCHANGES[index_name.upper()]
    straddle_strike = round_to_nearest_strike(index_name, spot_price)
    row['straddle_strike'] = straddle_strike

    lot_info = fetch_lot_size_info(api, index_name, straddle_strike, 'CE')
    lot_size = lot_info['lot_size']
    freeze_quantity = lot_info['freeze_quantity']
    quantities = _calculate_trade_quantities(trade_lot_size, lot_size, freeze_quantity)
        
        # Update row with lot information
    row.update({
        'onelot_quantity': quantities['onelot_quantity'],
        'split_quantity': quantities['split_quantity'],
        'total_quantity': quantities['total_quantity'],
        'chain_token': lot_info['symbol'],
        'exchange_fno': lot_info['exchange'],
        'close_today' : lot_info['close_today']
        })
    
    row['buy_hedge_at'] = buy_premium
    fetch_option_chain(api, row)

    buy_orders = []

    buy_pe, buy_ce = get_hedge_symbols(row)
       
    qty = row.get('total_quantity')

        
    if not buy_pe or not buy_ce:
        return []
        
    buy_pe = update_order_details(buy_pe, strategy_name, strategy_num, qty, 1.3)
    buy_ce = update_order_details(buy_ce, strategy_name, strategy_num, qty, 1.3)

    buy_orders.extend([buy_pe, buy_ce])

    split_quantity = safe_to_int(row.get("split_quantity"), 0)
    buy_orders = _execute_orders_and_update_status(api, buy_orders, split_quantity, "buy")
    
    order_amount = safe_to_float(row.get('orders_amount', 0))
        # Process buy orders (hedge)
    for order in buy_orders or []:
        if not order:
            continue
            
        final_prc = order.get('final_prc')
        qty = order.get('qty')    
        if final_prc and qty:
            try:
                order_value = safe_to_float(final_prc) * safe_to_float(qty) * -1
                order_amount += order_value
            except (ValueError, TypeError):
                print_error(f"Invalid final_prc or qty in order: {final_prc}, {qty}")
    
    row['main_orders'] = row['main_buy_orders'] = buy_orders
    row['orders_amount'] = order_amount
    
    print_success(f"Trade initialization completed successfully for {strategy_name} strategy!")
    print_line()
    after_trade = show_limit(api, display=1)
        
    print_info(f"Margin Before Trade Start: {print_amount_indian_style(before_trade)}, After Trade Start: {print_amount_indian_style(after_trade)}")
    print_info(f"Margin Used for {trade_lot_size}: {print_amount_indian_style(before_trade - after_trade)}")
    print_info(f"Margin Used for 1 lot : {print_amount_indian_style(((before_trade - after_trade)/trade_lot_size))}")
    print_star()


def buy_adjust(api, row: Dict[str, Any]) -> None:
    # Implementation for adjusting a buy strategy trade
    pass  # Replace with actual implementation