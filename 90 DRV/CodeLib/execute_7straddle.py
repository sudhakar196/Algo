from typing import Dict, Any
from .utility_functions import round_to_nearest_strike
from .api_live_price import fetch_spot_price, index_live_price
from .straddleshift import execute_straddle_strategy, moveup_straddle_strike, movedown_straddle_strike
from .display_format import print_success, print_info, print_error, print_highlight

def execute_7straddle(api, row: Dict[str, Any]) -> None:
    """Execute 7-straddle strategy (seven straddles)."""
    execute_straddle_strategy(api, row, straddle_count=7, strategy_display_name="7-straddle")

def manage_7straddle(api, row: Dict[str, Any]) -> None:
    # print("Managing 7-straddle strategy...")
    strategy_name = row.get('strategy_name')
    middle_strike = row.get('middle_strike')
    strikes_gap = row.get('strikes_gap')
    index_name = row['index_name']
    
    spot_price_new = index_live_price(api, index_name)
    if spot_price_new is None:
        print_error(f"Failed to fetch spot price for {index_name}. Cannot manage 7-straddle strategy.")
        return

    # Calculate upper and lower thresholds using straddle_count * strikes_gap
    upper_threshold = middle_strike + strikes_gap
    lower_threshold = middle_strike - strikes_gap

    if spot_price_new >= upper_threshold:
        print_highlight(f"Spot price {spot_price_new} is above upper threshold {upper_threshold} for {strategy_name}. Moving straddle up...")
        row['middle_strike_new'] = middle_strike + strikes_gap
        moveup_straddle_strike(api, row)

    elif spot_price_new <= lower_threshold:
        print_highlight(f"Spot price {spot_price_new} is below lower threshold {lower_threshold} for {strategy_name}. Moving straddle down...")
        row['middle_strike_new'] = middle_strike - strikes_gap
        movedown_straddle_strike(api, row)