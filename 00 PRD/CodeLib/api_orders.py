from NorenRestApiPy.NorenApi import NorenApi, position
import time
import concurrent.futures
from typing import List, Dict, Any, Callable
from .utility_print import print_info, print_error, print_success, print_warning

MAX_WORKERS = 10

def place_single_order(api, order: Dict[str, Any], order_type: str) -> Dict[str, Any]:
    try:
        return api.place_order(
            buy_or_sell=order_type,
            product_type="M",
            exchange=order.get("exchange"),
            tradingsymbol=order.get("symbol"),
            quantity=str(order.get("qty")),
            discloseqty=0,
            price_type="LMT",
            price=str(order.get("lmt_price")),
            trigger_price=None,
            retention="DAY",
            remarks=order.get("remarks")
        )
    except Exception as e:
        return {'stat': 'Not_Ok', 'emsg': str(e)}


def place_single_sl_order(api, order: Dict[str, Any], order_type: str) -> Dict[str, Any]:
    try:
        return api.place_order(
            buy_or_sell=order_type,
            product_type="M",
            exchange=order.get("exchange"),
            tradingsymbol=order.get("symbol"),
            quantity=str(order.get("qty")),
            discloseqty=0,
            price_type="'SL-LMT",
            price=str(order.get("lmt_price")),
            trigger_price=str(order.get("trigger_price")),
            retention="DAY",
            remarks=order.get("remarks")
        )
    except Exception as e:
        return {'stat': 'Not_Ok', 'emsg': str(e)}


def sort_orders_by_strike_and_type(orders: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Sort orders by strike price and option type."""
    return sorted(orders, key=lambda x: (x.get('strike_price', 0), x.get('option_type', '')))


def process_order_result(original_order: Dict[str, Any], result: Dict[str, Any], action: str) -> Dict[str, Any]:
    """Process API result and enhance order with status information."""
    enhanced_order = original_order.copy()
    
    if result and result.get('stat') == 'Ok':
        enhanced_order['norenordno'] = result.get('norenordno', 'N/A')
        enhanced_order['order_status'] = 'Success'
    else:
        enhanced_order['norenordno'] = None
        enhanced_order['order_status'] = 'Failed'
        enhanced_order['error_message'] = result.get('emsg', 'Unknown error') if result else 'No response'
        print_error(f"{action} order failed: {result}")
    
    return enhanced_order


def execute_concurrent_orders(api, orders: List[Dict[str, Any]], order_type: str, 
                             order_func: Callable, action_verb: str) -> List[Dict[str, Any]]:
    """Execute orders concurrently with unified processing logic."""
    if not orders:
        return []
    
    action = "buy" if order_type == "B" else "sell"
    print_info(f"Executing {len(orders)} {action} {action_verb} orders...")
    
    enhanced_orders = []
    
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            future_to_order = {
                executor.submit(order_func, api, order, order_type): order 
                for order in orders
            }
            
            for future in concurrent.futures.as_completed(future_to_order):
                original_order = future_to_order[future]
                try:
                    result = future.result()
                    enhanced_order = process_order_result(original_order, result, action)
                    enhanced_orders.append(enhanced_order)
                        
                except Exception as exc:
                    enhanced_order = original_order.copy()
                    enhanced_order['norenordno'] = None
                    enhanced_order['order_status'] = 'Exception'
                    enhanced_order['error_message'] = str(exc)
                    enhanced_orders.append(enhanced_order)
                    print_error(f"{action} order exception: {exc}")
        
        enhanced_orders = sort_orders_by_strike_and_type(enhanced_orders)
        time.sleep(1)
        return enhanced_orders
        
    except Exception as e:
        print_error(f"Error executing {action} orders: {e}")
        return []


def execute_basket_orders(api, orders: List[Dict[str, Any]], order_type: str) -> List[Dict[str, Any]]:
    return execute_concurrent_orders(api, orders, order_type, place_single_order, "")

def execute_basket_buy_orders(api, orders: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return execute_basket_orders(api, orders, "B")

def execute_basket_sell_orders(api, orders: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return execute_basket_orders(api, orders, "S")

def execute_basket_sl_orders(api, orders: List[Dict[str, Any]], order_type: str) -> List[Dict[str, Any]]:
    return execute_concurrent_orders(api, orders, order_type, place_single_sl_order, "SL")

def execute_basket_sl_buy_orders(api, orders: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return execute_basket_sl_orders(api, orders, "B")

def execute_basket_sl_sell_orders(api, orders: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return execute_basket_sl_orders(api, orders, "S")


def split_single_order(order: Dict[str, Any], split_quantity: int) -> List[Dict[str, Any]]:
    """Split a single order into multiple orders based on quantity limit."""
    total_qty = order.get('qty', 0)
    
    if total_qty <= split_quantity:
        single_order = order.copy()
        original_remarks = single_order.get('remarks', '')
        single_order['remarks'] = f"{original_remarks}_1" if original_remarks else "1"
        return [single_order]
    
    split_orders = []
    remaining_qty = total_qty
    order_count = 0
    original_remarks = order.get('remarks', '')
    
    while remaining_qty > 0:
        split_order = order.copy()
        current_qty = min(remaining_qty, split_quantity)
        split_order['qty'] = current_qty
        
        order_count += 1
        split_order['remarks'] = f"{original_remarks}_{order_count}" if original_remarks else str(order_count)
        
        split_orders.append(split_order)
        remaining_qty -= current_qty
    
    return split_orders


def split_orders_by_quantity(orders: List[Dict[str, Any]], split_quantity: int) -> List[Dict[str, Any]]:
    """Split multiple orders by quantity, maintaining original order structure."""
    if not orders or not split_quantity or split_quantity <= 0:
        return orders
    
    split_orders = []
    for order in orders:
        try:
            order_splits = split_single_order(order, split_quantity)
            split_orders.extend(order_splits)
        except Exception as e:
            print_error(f"Error splitting order: {e}")
            split_orders.append(order.copy())
    
    if len(split_orders) != len(orders):
        print_success(f"Order splitting: {len(orders)} → {len(split_orders)} orders")
    
    return split_orders


def get_single_order_status(api, order: Dict[str, Any]) -> Dict[str, Any]:
    try:
        norenordno = order.get('norenordno')
        if not norenordno:
            return {**order, 'final_status': 'No Order ID'}
        
        history_result = api.single_order_history(orderno=norenordno)
        
        if history_result and isinstance(history_result, list) and len(history_result) > 0:
            final_record = history_result[0]
            return {
                **order,
                'transaction_type': final_record.get('trantype'),
                'final_status': final_record.get('status'),
                'final_prc': final_record.get('avgprc', order.get('last_price')),
                'final_rejreason': final_record.get('rejreason', 0),
            }
        else:
            return {**order, 'final_status': 'No History'}
            
    except Exception as e:
        return {**order, 'final_status': 'Error', 'history_error': str(e)}


def cancel_single_order(api, order: Dict[str, Any]) -> Dict[str, Any]:
    """Cancel a single order using its norenordno."""
    try:
        norenordno = order.get('norenordno')
        if not norenordno:
            return {**order, 'cancel_status': 'No Order ID'}
        
        result = api.cancel_order(orderno=norenordno)
        
        if result and result.get('stat') == 'Ok':
            return {**order, 'cancel_status': 'Success', 'cancel_result': result}
        else:
            error_msg = result.get('emsg', 'Unknown error') if result else 'No response'
            return {**order, 'cancel_status': 'Failed', 'cancel_error': error_msg}
            
    except Exception as e:
        return {**order, 'cancel_status': 'Exception', 'cancel_error': str(e)}


def cancel_basket_orders(api, orders: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Cancel multiple orders concurrently."""
    if not orders:
        return []
    
    # Filter orders that have norenordno
    valid_orders = [order for order in orders if order.get('norenordno')]
    if not valid_orders:
        print_warning("No valid orders with order IDs to cancel")
        return orders
    
    print_info(f"Cancelling {len(valid_orders)} orders...")
    
    cancelled_orders = []
    successful_cancellations = 0
    failed_cancellations = 0
    
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            future_to_order = {
                executor.submit(cancel_single_order, api, order): order 
                for order in valid_orders
            }
            
            for future in concurrent.futures.as_completed(future_to_order):
                original_order = future_to_order[future]
                try:
                    cancelled_order = future.result()
                    
                    if cancelled_order.get('cancel_status') == 'Success':
                        successful_cancellations += 1
                        print_success(f"Cancelled order {cancelled_order.get('norenordno')} - {cancelled_order.get('symbol')}")
                    else:
                        failed_cancellations += 1
                        print_error(f"Failed to cancel order {cancelled_order.get('norenordno')} - {cancelled_order.get('symbol')}: {cancelled_order.get('cancel_error')}")
                    
                    cancelled_orders.append(cancelled_order)
                        
                except Exception as exc:
                    failed_cancellations += 1
                    error_order = {**original_order, 'cancel_status': 'Exception', 'cancel_error': str(exc)}
                    cancelled_orders.append(error_order)
                    print_error(f"Exception cancelling order {original_order.get('norenordno')}: {exc}")
        
        # Add orders without norenordno back to the list
        invalid_orders = [order for order in orders if not order.get('norenordno')]
        all_orders = cancelled_orders + invalid_orders
        
        print_info(f"Cancellation summary - Success: {successful_cancellations}, Failed: {failed_cancellations}")
        all_orders = sort_orders_by_strike_and_type(all_orders)
        
        return all_orders
        
    except Exception as e:
        print_error(f"Error cancelling orders: {e}")
        return orders


def update_orders_status(api, orders: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Update status of multiple orders concurrently."""
    if not orders:
        return []
    
    time.sleep(2)  # Wait for 2 seconds to ensure orders are processed
    
    updated_orders = []
    
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            future_to_order = {
                executor.submit(get_single_order_status, api, order): order 
                for order in orders
            }
            
            for future in concurrent.futures.as_completed(future_to_order):
                original_order = future_to_order[future]
                try:
                    updated_order = future.result()
                    updated_orders.append(updated_order)
                        
                except Exception as exc:
                    error_order = {**original_order, 'final_status': 'Exception'}
                    updated_orders.append(error_order)
        
        updated_orders = sort_orders_by_strike_and_type(updated_orders)
        
        # Print order status after concurrent execution is complete
        for updated_order in updated_orders:
            order_id = updated_order.get('norenordno')
            final_status = updated_order.get('final_status')
            symbol = updated_order.get('symbol')
            quantity = updated_order.get('qty')
            final_prc = updated_order.get('final_prc', 0)
            final_rejreason = updated_order.get('final_rejreason')
            transaction_type = updated_order.get('transaction_type')
            
            if final_status == "COMPLETE":
                print_success(f"Order {order_id} - {symbol}, B/S: {transaction_type}, Qty: {quantity}, price: {final_prc}")
            else:
                print_error(f"Order {order_id} - {symbol}, B/S: {transaction_type}, Qty: {quantity}, price: {final_prc}, Status: {final_status}, Reason: {final_rejreason}")

        return updated_orders
        
    except Exception as e:
        print_error(f"Error updating order status: {e}")
        return orders

