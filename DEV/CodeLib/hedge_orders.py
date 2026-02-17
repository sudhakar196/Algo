from typing import Dict, Any, List

from .api_orders import execute_basket_buy_orders, update_orders_status
from .order_common import prepare_hedge_orders, process_orders_with_split


def prepare_and_execute_hedge_orders(row: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Prepare hedge orders and execute them as buy orders using row split quantity."""
    orders = prepare_hedge_orders(row)
    if not orders:
        return []

    orders = process_orders_with_split(orders, row.get("split_quantity"))
    api = row.get("api")
    orders = execute_basket_buy_orders(api, orders)
    update_orders_status(api, orders)
    orders.sort(key=lambda x: x.get('strike_price'))
    row['hedge_orders'] = orders
    return orders
