from typing import Dict, Any
from .constants import TRADING_STRATEGIES
from .utility_print import print_success, print_error, print_info, print_line, print_warning, print_strategy
from .straddleshift import straddleshift_start, straddleshift_adjust
from .strangle_sell import strangle_start, strangle_adjust   
from .straddle_sell import straddle_start, straddle_adjust   
from .strangle_buy import buy_start, buy_adjust

def trade_handler_start(row: Dict[str, Any]) -> None:

    # Validate strategy name
    strategy_name = row.get('strategy_name')
    if not strategy_name:
        raise ValueError("Strategy name is required in row data")
        
    strategy_upper = strategy_name.upper()
    
    if strategy_upper not in TRADING_STRATEGIES:
        available = ", ".join(TRADING_STRATEGIES.keys())
        raise ValueError(f"Unknown strategy: {strategy_name}. Available: {available}")
    
    # Strategy management handlers mapping
    strategy_handlers = {
        "STRADDLESHIFT": straddleshift_start,
        "STRANGLEBUY": buy_start,
        "STRANGLESELL": strangle_start,
        "STRADDLESELL": straddle_start,
    }
    
    # Get and execute handler
    handler = strategy_handlers.get(strategy_upper)
    if not handler:
        raise NotImplementedError(f"Strategy handler for {strategy_name} not implemented")
    
    try:
        handler(row)
    except Exception as e:
        print_error(f"Error managing {strategy_name} strategy: {str(e)}")
        raise


def trade_handler_monitor(row: Dict[str, Any]) -> None:

    # Validate strategy name
    strategy_name = row.get('strategy_name')
    if not strategy_name:
        raise ValueError("Strategy name is required in row data")
        
    strategy_upper = strategy_name.upper()
    
    if strategy_upper not in TRADING_STRATEGIES:
        available = ", ".join(TRADING_STRATEGIES.keys())
        raise ValueError(f"Unknown strategy: {strategy_name}. Available: {available}")
    
    # Strategy management handlers mapping
    strategy_handlers = {
        "STRADDLESHIFT": straddleshift_adjust,
        "STRANGLEBUY": buy_adjust,
        "STRANGLESELL": strangle_adjust,
        "STRADDLESELL": straddle_adjust,
    }
    
    # Get and execute handler
    handler = strategy_handlers.get(strategy_upper)
    if not handler:
        raise NotImplementedError(f"Strategy handler for {strategy_name} not implemented")
    
    try:
        handler(row)
    except Exception as e:
        print_error(f"Error managing {strategy_name} strategy: {str(e)}")
        raise
