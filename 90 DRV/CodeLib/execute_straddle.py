from typing import Dict, Any
from .straddleshift import execute_straddle_strategy

def execute_straddle(api, row: Dict[str, Any]) -> None:
    """Execute standard straddle strategy (single straddle)."""
    execute_straddle_strategy(api, row, straddle_count=1, strategy_display_name="standard straddle")
def manage_straddle(api, row: Dict[str, Any]) -> None:
    """Manage standard straddle strategy (single straddle)."""
    execute_straddle_strategy(api, row, straddle_count=1, strategy_display_name="standard straddle")