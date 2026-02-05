from typing import Dict, Any, Optional

from .api_limits import show_limit
def strangle_start(api, row: Dict[str, Any]) -> None:
    before_trade = show_limit(api, display=2)
    
    # Implementation for starting a strangle strategy trade
    pass  # Replace with actual implementation
def strangle_adjust(api, row: Dict[str, Any]) -> None:
    # Implementation for adjusting a strangle strategy trade
    pass  # Replace with actual implementation