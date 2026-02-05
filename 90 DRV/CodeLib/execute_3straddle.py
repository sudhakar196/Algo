from typing import Dict, Any
from .straddleshift import execute_straddle_strategy

def execute_3straddle(api, row: Dict[str, Any]) -> None:
    """Execute 3-straddle strategy (three straddles)."""
    execute_straddle_strategy(api, row, straddle_count=3, strategy_display_name="3-straddle")
def manage_3straddle(api, row: Dict[str, Any]) -> None:
    """Manage 3-straddle strategy (three straddles)."""
    execute_straddle_strategy(api, row, straddle_count=3, strategy_display_name="3-straddle")