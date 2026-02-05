from datetime import datetime
from colorama import Fore

def move_closed_strategies(strategies, closed_strategies):
    """
    Moves strategies marked as trade_closed to the closed_strategies list and removes them from strategies.
    Prevents duplicate entries using an internal closed_set.
    """
    closed_set = set()
    for row in closed_strategies:
        sn = row.get('strategy_number')
        if sn:
            closed_set.add(sn)
    for row in strategies[:]:  # Iterate over a copy of the list
        if row.get('trade_closed'):
            sn = row.get('strategy_number')
            if sn not in closed_set:
                closed_strategies.append(row)
                closed_set.add(sn)
            strategies.remove(row)

def should_skip_strategy_trade_start_time(row):
    """
    Returns True if the strategy should be skipped based on trade_start_time.
    """
    trade_start_time = row.get('trade_start_time')
    if trade_start_time:
        try:
            start_time_obj = datetime.strptime(trade_start_time, '%H:%M:%S').time()
            return datetime.now().time() < start_time_obj
        except Exception as e:
            print(Fore.RED + f"Error parsing trade_start_time for strategy_number {row.get('strategy_number')}: {e}")
            return True
    return False

def should_skip_strategy_trade_closed(row):
    """
    Returns True if the strategy should be skipped based on trade_closed.
    """
    trade_closed = row.get('trade_closed')
    if trade_closed:
        return True
    return False

