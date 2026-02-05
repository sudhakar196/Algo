from NorenRestApiPy.NorenApi import NorenApi, position
import time
import concurrent.futures
from typing import List, Dict, Any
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


def execute_basket_orders(api, orders: List[Dict[str, Any]], order_type: str) -> List[Dict[str, Any]]:
    if not orders:
        return []
    
    action = "buy" if order_type == "B" else "sell"
    print_info(f"Executing {len(orders)} {action} orders...")
    
    enhanced_orders = []
    successful_orders = 0
    failed_orders = 0
    
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            future_to_order = {
                executor.submit(place_single_order, api, order, order_type): order 
                for order in orders
            }
            
            for future in concurrent.futures.as_completed(future_to_order):
                original_order = future_to_order[future]
                try:
                    result = future.result()
                    enhanced_order = original_order.copy()
                    
                    if result and result.get('stat') == 'Ok':
                        successful_orders += 1
                        enhanced_order['norenordno'] = result.get('norenordno', 'N/A')
                        enhanced_order['order_status'] = 'Success'
                    else:
                        failed_orders += 1
                        enhanced_order['norenordno'] = None
                        enhanced_order['order_status'] = 'Failed'
                        enhanced_order['error_message'] = result.get('emsg', 'Unknown error') if result else 'No response'
                        print_error(f"{action} order failed: {result}")
                    
                    enhanced_orders.append(enhanced_order)
                        
                except Exception as exc:
                    failed_orders += 1
                    enhanced_order = original_order.copy()
                    enhanced_order['norenordno'] = None
                    enhanced_order['order_status'] = 'Exception'
                    enhanced_order['error_message'] = str(exc)
                    enhanced_orders.append(enhanced_order)
                    print_error(f"{action} order exception: {exc}")
        
        # print_info(f"{action} summary - Success: {successful_orders}, Failed: {failed_orders}")
        enhanced_orders.sort(key=lambda x: x.get('option_type'))
        enhanced_orders.sort(key=lambda x: x.get('strike_price'))
        time.sleep(1)
        return enhanced_orders
        
    except Exception as e:
        print_error(f"Error executing {action} orders: {e}")
        return []


def execute_basket_buy_orders(api, orders: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return execute_basket_orders(api, orders, "B")


def execute_basket_sell_orders(api, orders: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return execute_basket_orders(api, orders, "S")


def display_span_results(result: Dict[str, Any]) -> None:
    span_margin = result.get('span')
    exposure_margin = result.get('expo')
    print_info(f"Span Required: ₹{span_margin}")
    print_info(f"Exposure Margin: ₹{exposure_margin}")


def calculate_span_from_orders(api, buy_orders: List[Dict[str, Any]], sell_orders: List[Dict[str, Any]], row: Dict[str, Any]) -> Dict[str, Any]:
    buy_orders = buy_orders or []
    sell_orders = sell_orders or []
    
    if not buy_orders and not sell_orders:
        return {'stat': 'Not_Ok', 'emsg': 'No orders provided'}
    
    positionlist = []
    
    for buy_order in buy_orders:
        try:
            pos = position()
            pos.prd = 'H' 
            pos.exch = buy_order.get('exchange')
            pos.instname = buy_order.get('instruments')
            pos.symname = buy_order.get('symbolName')
            pos.exd = buy_order.get('expiry_date')
            pos.optt = buy_order.get('option_type')
            pos.strprc = str(int(buy_order.get('strike_price')))
            pos.buyqty = str(buy_order.get('qty'))
            pos.sellqty = '0'
            pos.netqty = pos.buyqty
            positionlist.append(pos)
        except Exception as e:
            print_error(f"Error processing buy order: {e}")
    
    for sell_order in sell_orders:
        try:
            pos = position()
            pos.prd = 'H' 
            pos.exch = sell_order.get('exchange')
            pos.instname = sell_order.get('instruments')
            pos.symname = sell_order.get('symbolName')
            pos.exd = sell_order.get('expiry_date')
            pos.optt = sell_order.get('option_type')
            pos.strprc = str(int(sell_order.get('strike_price')))
            pos.buyqty = '0'
            pos.sellqty = str(sell_order.get('qty'))
            pos.netqty = str(sell_order.get('qty') * -1)
            positionlist.append(pos)
        except Exception as e:
            print_error(f"Error processing sell order: {e}")
    
    if not positionlist:
        return {'stat': 'Not_Ok', 'emsg': 'No valid positions created'}
    
    try:
        result = api.span_calculator(api._NorenApi__accountid, positionlist)
        
        if result and result.get('stat') == 'Ok':
            display_span_results(result)
            return {
                'stat': 'Ok',
                'span_margin': result.get('span', 0),
                'exposure_margin': result.get('expsn', 0), 
                'total_margin': result.get('totmrg', 0),
                'span_details': result
            }
        
        return result or {'stat': 'Not_Ok', 'emsg': 'API returned None'}
        
    except Exception as api_error:
        print_error(f"Span calculator API error: {api_error}")
        return {'stat': 'Not_Ok', 'emsg': str(api_error)}

def split_single_order(order: Dict[str, Any], split_quantity: int, order_index: int) -> List[Dict[str, Any]]:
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
    if not orders or not split_quantity or split_quantity <= 0:
        return orders
    
    split_orders = []
    for i, order in enumerate(orders, 1):
        try:
            order_splits = split_single_order(order, split_quantity, i)
            split_orders.extend(order_splits)
        except Exception as e:
            print_error(f"Error splitting order {i}: {e}")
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
        all_orders.sort(key=lambda x: x.get('option_type', ''))
        all_orders.sort(key=lambda x: x.get('strike_price', 0))
        
        return all_orders
        
    except Exception as e:
        print_error(f"Error cancelling orders: {e}")
        return orders


def update_orders_status(api, orders: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if not orders:
        return []
    
    # print_info(f"Updating status for {len(orders)} orders...")
    time.sleep(2)  # Wait for 2 seconds to ensure orders are processed
    
    updated_orders = []
    successful_updates = 0
    failed_updates = 0
    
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
                    
                    if updated_order.get('history_error') is None:
                        successful_updates += 1
                    else:
                        failed_updates += 1
                    
                    updated_orders.append(updated_order)
                        
                except Exception as exc:
                    failed_updates += 1
                    error_order = {**original_order, 'final_status': 'Exception'}
                    updated_orders.append(error_order)
        
        # print_info(f"Status update - Success: {successful_updates}, Failed: {failed_updates}")
        updated_orders.sort(key=lambda x: x.get('option_type'))
        updated_orders.sort(key=lambda x: x.get('strike_price'))
        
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

