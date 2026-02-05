from typing import Dict, Any
from .constants import TRADING_STRATEGIES
from .utility_print import print_success, print_error, print_info, print_line, print_warning, print_strategy
from .straddleshift import straddleshift_start, straddleshift_adjust
from .strangle import strangle_start, strangle_adjust   
from .straddle import straddle_start, straddle_adjust   
from .buy import buy_start, buy_adjust


# Strategy handler mappings for execution and management
STRATEGY_EXECUTION_HANDLERS = {
    "STRADDLESHIFT": straddleshift_start,
    "STRANGLE": strangle_start,
    "STRADDLE": straddle_start,
    "BUY": buy_start, 
}

STRATEGY_MANAGEMENT_HANDLERS = {
    "STRADDLESHIFT": straddleshift_adjust,
    "STRANGLE": strangle_adjust,
    "STRADDLE": straddle_adjust,
    "BUY": buy_adjust, 
}

def trade_handler_start(api, row: Dict[str, Any]) -> None:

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
        "BUYHEDGE": buy_start,

    }
    
    # Get and execute handler
    handler = strategy_handlers.get(strategy_upper)
    if not handler:
        raise NotImplementedError(f"Strategy handler for {strategy_name} not implemented")
    
    try:
        handler(api, row)
    except Exception as e:
        print_error(f"Error managing {strategy_name} strategy: {str(e)}")
        raise


def trade_handler_monitor(api, row: Dict[str, Any]) -> None:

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
        "BUYHEDGE": buy_adjust,
    }
    
    # Get and execute handler
    handler = strategy_handlers.get(strategy_upper)
    if not handler:
        raise NotImplementedError(f"Strategy handler for {strategy_name} not implemented")
    
    try:
        handler(api, row)
    except Exception as e:
        print_error(f"Error managing {strategy_name} strategy: {str(e)}")
        raise
