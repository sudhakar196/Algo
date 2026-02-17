from typing import Dict, Any, List, Optional, Tuple
from colorama import init

from .utility_print import print_warning

def get_pe_hedge_symbols(row: Dict[str, Any]) -> Optional[str]:
    """
    Returns a single PE hedge symbol based on conditions:
    1. Strike price below straddle_strike - min_hedge_gap
    2. Price not less than buy_hedge_at
    3. If neither condition is satisfied, return the first record
    """
    
    if 'option_chain_pe' not in row:
        return None
    
    buy_hedge_at = row.get('buy_hedge_at')
    straddle_strike = row.get('straddle_strike')
    min_hedge_gap = row.get('min_hedge_gap')
    option_chain_pe = row['option_chain_pe']
    
    if not option_chain_pe:
        return None
    
    # Calculate the minimum strike threshold
    min_strike_threshold = straddle_strike - min_hedge_gap
    
    # Filter options: keep only those below the minimum strike threshold, then reverse
    temp_option_chain_pe = list(reversed([option for option in option_chain_pe if option.get('strike_price') < min_strike_threshold]))
            
    # First, try to find an option that satisfies both conditions
    for option in temp_option_chain_pe:
        option_price = option.get('last_price')
        # Check if both conditions are satisfied
        if option_price <= buy_hedge_at:
            return option
    print_warning(f"Selecting the first available option with strike {option.get('strike_price')} and hedge price {option.get('last_price')}.")
    return option

def get_ce_hedge_symbols(row: Dict[str, Any]) -> Optional[str]:
    """
    Returns a single CE hedge symbol based on conditions:
    1. Strike price above straddle_strike + min_hedge_gap
    2. Price not less than buy_hedge_at
    3. If neither condition is satisfied, return the first record
    Note: Processes option_chain_ce in reverse order for optimal selection
    """
    
    if 'option_chain_ce' not in row:
        return None
    
    buy_hedge_at = row.get('buy_hedge_at')
    straddle_strike = row.get('straddle_strike')
    min_hedge_gap = row.get('min_hedge_gap')
    
    option_chain_ce = row['option_chain_ce']
    
    if not option_chain_ce:
        return None
    
    # Calculate the maximum strike threshold
    max_strike_threshold = straddle_strike + min_hedge_gap

    # Filter options: keep only those above the maximum strike threshold
    temp_option_chain_ce = [option for option in option_chain_ce if option.get('strike_price') > max_strike_threshold]

    # First, try to find an option that satisfies both conditions
    # Process in reverse order for CE options
    for option in temp_option_chain_ce:
        option_price = option.get('last_price')
        if option_price <= buy_hedge_at:
            return option
    
    print_warning(f"Selecting the first available option with strike {option.get('strike_price')} and hedge price {option.get('last_price')}.")
    
    return option

def get_hedge_symbols(row: Dict[str, Any]) -> Tuple[Optional[str], Optional[str]]:
    """
    Returns both hedge symbols as a tuple (pe_hedge, ce_hedge).
    """
    
    pe_hedge = get_pe_hedge_symbols(row)
    ce_hedge = get_ce_hedge_symbols(row)
    
    # Return both PE and CE hedge symbols
    return pe_hedge, ce_hedge

def get_straddle_symbols(row: Dict[str, Any]) -> Tuple[List[Dict], List[Dict]]:
    """
    Returns exact number of complete straddle option records as specified by straddle_count.
    Gets complete option data with straddle_strike as the center/middle strike.
    
    Args:
        row: Dictionary containing option chain data, straddle strike, and straddle_count
        
    Returns:
        Tuple of (pe_options, ce_options) lists containing exactly straddle_count complete option records each
    """
    
    if 'option_chain_pe' not in row or 'option_chain_ce' not in row:
        return [], []
    
    straddle_strike = row.get('straddle_strike')
    straddle_count = row.get('straddle_count')
    option_chain_pe = row['option_chain_pe']
    option_chain_ce = row['option_chain_ce']
    
    if not option_chain_pe or not option_chain_ce or not straddle_strike or not straddle_count:
        return [], []
    
    # Find ATM index in PE chain
    atm_index = -1
    for i, pe_option in enumerate(option_chain_pe):
        if pe_option.get('strike_price') == straddle_strike:
            atm_index = i
            break
    
    if atm_index == -1:
        # If exact ATM not found, return empty lists
        return [], []
    
    # Calculate start and end indices to get exactly straddle_count symbols
    # with straddle_strike as the middle
    if straddle_count == 1:
        # Only ATM strike
        start_index = atm_index
        end_index = atm_index + 1
    else:
        # Calculate how many strikes on each side of ATM
        strikes_each_side = (straddle_count - 1) // 2
        
        # For odd straddle_count: ATM is in the center
        # For even straddle_count: ATM is slightly off-center
        start_index = max(0, atm_index - strikes_each_side)
        end_index = min(len(option_chain_pe), start_index + straddle_count)
        
        # Adjust if we can't get enough strikes on one side
        if end_index - start_index < straddle_count:
            # Try to extend the start_index if possible
            needed = straddle_count - (end_index - start_index)
            start_index = max(0, start_index - needed)
    
    pe_options = []
    ce_options = []
    
    # Extract exactly straddle_count complete option records
    for i in range(start_index, end_index):
        if i < len(option_chain_pe) and i < len(option_chain_ce) and len(pe_options) < straddle_count:
            pe_option = option_chain_pe[i]
            ce_option = option_chain_ce[i]
            
            # Check if both options have valid data
            if pe_option and ce_option:
                pe_options.append(pe_option)  # Return complete PE option record
                ce_options.append(ce_option)  # Return complete CE option record
    
    return pe_options, ce_options

# Keep the old function name for backward compatibility
def get_7straddle_symbols(row: Dict[str, Any]) -> Tuple[List[Dict], List[Dict]]:
    """
    Backward compatibility wrapper for get_straddle_symbols with 7 strikes.
    Returns complete option records instead of just symbols.
    """
    row_copy = row.copy()
    row_copy['straddle_count'] = 7
    return get_straddle_symbols(row_copy)