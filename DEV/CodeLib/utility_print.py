from typing import Any, Dict
from colorama import Fore, Back, Style, init
from datetime import datetime
from tabulate import tabulate
import shutil
import os

# Initialize colorama for Windows compatibility
init(autoreset=True)

# Display width for separators and formatting
DISPLAY_WIDTH = 150

def clear_terminal():
    """Clear the terminal screen (cross-platform)."""
    os.system('cls' if os.name == 'nt' else 'clear')

def print_success(message: str):
    """Print success message in green."""
    print(f"{Fore.GREEN}✓ {message}{Style.RESET_ALL}")

def print_info(message: str):
    """Print info message in blue."""
    print(f"{Fore.CYAN}ℹ {message}{Style.RESET_ALL}")

def print_margin_used(row: Dict[str, Any]):
    """Print margin usage summary using values stored in row."""
    before_trade = row.get('before_trade', 0)
    after_trade = row.get('after_trade', 0)
    trade_lot_size = row.get('trade_lot_size', 0)
    margin_used = before_trade - after_trade
    per_lot = (margin_used / trade_lot_size) if trade_lot_size else 0

    print_info(
        f"Margin Before Trade Start: {print_amount_indian_style(before_trade)}, "
        f"After Trade Start: {print_amount_indian_style(after_trade)}"
    )
    print_info(
        f"Margin Used for {trade_lot_size}: {print_amount_indian_style(margin_used)}"
    )
    print_info(
        f"Margin Used for 1 lot : {print_amount_indian_style(per_lot)}"
    )

def print_warning(message: str):
    """Print warning message in yellow."""
    print(f"{Fore.YELLOW}⚠ WARNING: {message}{Style.RESET_ALL}")

def print_error(message: str):
    """Print error message in red."""
    print(f"{Fore.RED}✗ ERROR: {message}{Style.RESET_ALL}")

def print_header(message: str):
    """Print header message with background."""
    print(f"{Back.BLUE}{Fore.WHITE} {message} {Style.RESET_ALL}")

def print_header_star(message: str):
    """Print header message with background."""
    print_star()
    print(f"{Back.BLUE}{Fore.WHITE} {message} {Style.RESET_ALL}")
    print_star()
    
def print_highlight(message: str):
    """Print highlighted message in magenta."""
    print(f"{Fore.MAGENTA}★ {message}{Style.RESET_ALL}")

def print_data(label: str, value: Any, color: str = Fore.WHITE):
    """Print data with label and value."""
    print(f"{Fore.LIGHTYELLOW_EX}{label}:{Style.RESET_ALL} {color}{value}{Style.RESET_ALL}")

def print_progress(message: str, elapsed_time: float = None):
    """Print progress message with timing."""
    if elapsed_time:
        print(f"{Fore.GREEN}⏱ {message} (completed in {elapsed_time:.2f}s){Style.RESET_ALL}")
    else:
        print(f"{Fore.YELLOW}⏳ {message}...{Style.RESET_ALL}")

def print_strategy(row: Dict[str, Any]):
    """Print strategy execution message."""
    from typing import Dict, Any
    strategy_num = row.get('strategy_number')
    strategy_name = row.get('strategy_name')
    index_name = row.get('index_name')
    trade_lot_size = row.get('trade_lot_size')
    straddle_count = row.get('straddle_count')
    buy_premium = row.get('premium_at')
    
    # Construct message based on available fields
    msg_parts = [f"{strategy_num}", f"{strategy_name}", f"{index_name}", f"Lots : {trade_lot_size}"]
    if straddle_count:
        msg_parts.append(f"straddle count: {straddle_count}")
    if buy_premium:
        msg_parts.append(f"Buy Premium : {buy_premium}")
    
    message = " | ".join(msg_parts)
    print(f"⏳\t\t {Back.MAGENTA}{Fore.WHITE} Executing Strategy... : {message.upper()} {Style.RESET_ALL}")

def print_closed_strategy(strategy_name: str):
    """Print closed strategy message."""
    print(f"⏳\t\t {Back.MAGENTA}{Fore.WHITE} Closing Strategy... : {strategy_name.upper()} {Style.RESET_ALL}")

def print_space():
    """Print an empty line for spacing."""
    print()
    
def print_line():
    """Print a separator line."""
    print(f"{Fore.LIGHTBLUE_EX}{'-'*DISPLAY_WIDTH}{Style.RESET_ALL}")

def print_line_space():
    """Print a separator line."""
    print(f"{Fore.LIGHTBLUE_EX}{'-'*DISPLAY_WIDTH}{Style.RESET_ALL}")
    print()

def print_star():
    """Print a separator line."""
    print(f"{Fore.LIGHTBLUE_EX}{'*'*DISPLAY_WIDTH}{Style.RESET_ALL}")



def print_mw(text: str):
    print(f"⏳\t\t {Back.MAGENTA}{Fore.WHITE} {text} {Style.RESET_ALL}")


def print_table(strategies: list, columns: list, display_headers: list, title: str = None):
    """
    Generic table printing function that handles formatting and display for any table.
    
    Args:
        strategies: List of dictionaries with strategy/trade data
        columns: List of column keys to extract from each row
        display_headers: List of display header names (must match columns length)
        title: Optional title to display above the table
    """
    # Prepare string matrix
    lt_values = [
        [str(row.get(col, '')) for col in columns]
        for row in strategies
    ]

    # Terminal width and layout
    term_width = shutil.get_terminal_size((120, 20)).columns
    gap = 3  # spaces between columns (including separators)

    # Minimum width per column (at least header length or 4)
    min_widths = [max(4, len(h)) for h in display_headers]

    # Max content width for each column (cap to 30 by default)
    content_max = []
    for i in range(len(columns)):
        col_len = max((len(r[i]) for r in lt_values), default=0)
        content_max.append(min(max(col_len, len(display_headers[i])), 30))

    widths = [max(min_widths[i], content_max[i]) for i in range(len(columns))]

    # Reduce widths if total exceeds terminal width
    total_width = sum(widths) + gap * (len(widths) - 1)
    max_allowed = max(40, term_width - 4)
    while total_width > max_allowed:
        idx = max(range(len(widths)), key=lambda j: widths[j] - min_widths[j])
        if widths[idx] > min_widths[idx]:
            widths[idx] -= 1
            total_width -= 1
        else:
            break

    # Print title if provided
    if title:
        print(Fore.LIGHTCYAN_EX + title + Style.RESET_ALL)

    # Print top border
    print(Fore.CYAN + "\n" + "="*  min(term_width, max_allowed, DISPLAY_WIDTH) + Style.RESET_ALL)

    # Print header row (green)
    header_parts = [f"{display_headers[i]:^{widths[i]}}" for i in range(len(display_headers))]
    header_line = " | ".join(header_parts)
    print(Fore.LIGHTGREEN_EX + header_line + Style.RESET_ALL)

    # Print separator under header
    print(Fore.CYAN + "-"*  min(term_width, max_allowed, DISPLAY_WIDTH) + Style.RESET_ALL)

    # Print data rows (white), truncating when needed
    for row_idx, row in enumerate(strategies):
        parts = []
        for col_idx, col_name in enumerate(columns):
            if col_name == 'pnl_total':
                # Format pnl_total with color and Indian-style formatting
                try:
                    pnl_value = float(row.get(col_name, 0))
                    formatted_value = print_amount_indian_style(pnl_value)
                    colored_value = print_pnl_amount(pnl_value).replace('\x1b[', '').replace('m', '')
                    # Extract the numeric part from colored_value and use the formatted Indian style
                    if pnl_value > 0:
                        v = f"{Fore.GREEN}+{formatted_value}{Style.RESET_ALL}"
                    elif pnl_value < 0:
                        v = f"{Fore.RED}{formatted_value}{Style.RESET_ALL}"
                    else:
                        v = f"{Fore.WHITE}{formatted_value}{Style.RESET_ALL}"
                except (ValueError, TypeError):
                    v = str(row.get(col_name, ''))
            else:
                v = str(row.get(col_name, ''))
            
            # Strip ANSI codes for length calculation
            v_stripped = v.replace('\x1b[', '').replace('m', '')
            for fg_code in [Fore.GREEN, Fore.RED, Fore.WHITE, Style.RESET_ALL]:
                v_stripped = v_stripped.replace(fg_code, '')
            
            if len(v_stripped) > widths[col_idx]:
                v_stripped = v_stripped[: max(0, widths[col_idx] - 1)] + "…"
            
            # Center padding
            padding = widths[col_idx] - len(v_stripped)
            left_pad = padding // 2
            right_pad = padding - left_pad
            
            if '\x1b[' in v:  # Has color codes
                parts.append(f"{' ' * left_pad}{v}{' ' * right_pad}")
            else:
                parts.append(f"{v_stripped:^{widths[col_idx]}}")
        
        print(Fore.WHITE + " | ".join(parts) + Style.RESET_ALL)

    # Print bottom border
    print(Fore.CYAN + "="*  min(term_width, max_allowed, DISPLAY_WIDTH) + Style.RESET_ALL)


def print_closed_strategies(strategies):
    """
    Displays a formatted table of closed strategies.
    """
    columns = [
        'strategy_number',
        'index_name',
        'trade_lot_size',
        'strategy_name',
        'staddle_sell_number',
        'straddle_shift_gap',
        'premium_at',
        'trade_stop_loss',
        'trade_start_time',
        'trade_end_time',
        'pnl_total'
    ]
    
    display_headers = [
        'Stg#',
        'Index',
        'Lots',
        'Strategy',
        'Straddles',
        'Straddle Gap',
        'Premium@',
        'SL%',
        'Start Time',
        'End Time',
        'PnL'
    ]
    
    print_table(strategies, columns, display_headers)

def print_strategies(strategies):
    """
    Displays a compact table of active strategies that fits the terminal width.
    """
    columns = [
        'strategy_number',
        'index_name',
        'trade_lot_size',
        'strategy_name',
        'staddle_sell_number',
        'straddle_shift_gap',
        'premium_at',
        'trade_stop_loss',
        'trade_start_time',
        'trade_end_time',
        'pnl_total'
    ]

    display_headers = [
        'Stg#',
        'Index',
        'Lot',
        'Strategy',
        'Straddles',
        'Straddle Gap',
        'Premium@',
        'SL%',
        'Start',
        'End',
        'PnL'
    ]

    print_table(strategies, columns, display_headers)

def print_closed_trades(closed_strategies):
    """
    Displays a message and a formatted table of closed strategies.
    """
    print_space()
    print_line()

    print(f"⏳\t\t {Back.MAGENTA}{Fore.WHITE} Displaying Closed Strategy... : {len(closed_strategies)} Closed {Style.RESET_ALL}")
    # now_str = datetime.now().strftime('%H:%M:%S')
    # print(Fore.LIGHTCYAN_EX + f"\n[Closed Trades Table Display at {now_str}]" + Style.RESET_ALL)
    print_closed_strategies(closed_strategies)

def print_stategies_at_intervel(strategies, closed_strategies):
    """
    Displays active and closed strategies tables with timestamps.
    """
    now_str = datetime.now().strftime('%H:%M:%S')
    print(Fore.YELLOW + f"\n[Active Strategies Table Display at {now_str}]" + Style.RESET_ALL)
    print_strategies(strategies)
    if closed_strategies:
        print(Fore.LIGHTCYAN_EX + f"\n[Closed Strategies Table Display at {now_str}]" + Style.RESET_ALL)
        print_strategies(closed_strategies)

def print_pnl_amount(pnl_value: float) -> str:
    """
    Format PnL value with appropriate color (green for profit, red for loss).
    
    Args:
        pnl_value: PnL amount to format
        
    Returns:
        Formatted string with color codes
    """
    try:
        if pnl_value > 0:
            return f"{Fore.GREEN}+{pnl_value:.2f}{Style.RESET_ALL}"
        elif pnl_value < 0:
            return f"{Fore.RED}{pnl_value:.2f}{Style.RESET_ALL}"
        else:
            return f"{Fore.WHITE}{pnl_value:.2f}{Style.RESET_ALL}"
    except Exception:
        return f"{Fore.WHITE}0.00{Style.RESET_ALL}"

def format_pnl_indian_style(pnl_value: float) -> str:
    """
    Format PnL value with appropriate color and Indian-style formatting.
    Combines print_amount_indian_style with color coding based on profit/loss.
    
    Args:
        pnl_value: PnL amount to format
        
    Returns:
        Formatted string with color codes and Indian style (CR, Laks, K)
        
    Examples:
        format_pnl_indian_style(22055275) -> Green colored "2.2 CR"
        format_pnl_indian_style(-8981139) -> Red colored "-89.81 Laks"
    """
    try:
        formatted = print_amount_indian_style(pnl_value)
        if pnl_value > 0:
            return f"{Fore.GREEN}+{formatted}{Style.RESET_ALL}"
        elif pnl_value < 0:
            return f"{Fore.RED}{formatted}{Style.RESET_ALL}"
        else:
            return f"{Fore.WHITE}{formatted}{Style.RESET_ALL}"
    except Exception:
        return f"{Fore.WHITE}0{Style.RESET_ALL}"
    
def print_amount_indian_style(amount):
    """
    Format numbers in Indian style with words (CR for crores, Laks for lakhs).
    
    Args:
        amount: Input amount (string, int, float, or None)
        
    Returns:
        String formatted in Indian words style
        
    Examples:
        print_amount_indian_style(22055275) -> "2.2 CR"
        print_amount_indian_style(8981139) -> "89.81 Laks"
        print_amount_indian_style(125000) -> "1.25 Laks"
        print_amount_indian_style(50000) -> "50K"
        print_amount_indian_style(5000) -> "5K"
    """
    try:
        n = int(amount)
    except (ValueError, TypeError):
        return str(amount)
    
    abs_n = abs(n)
    sign = '-' if n < 0 else ''
    
    # Convert to crores (1 crore = 10,000,000)
    if abs_n >= 10000000:
        crores = abs_n / 10000000
        if crores >= 100:
            # For 100+ crores, show without decimal
            return f"{sign}{crores:.0f} CR"
        else:
            # For less than 100 crores, show with decimals
            return f"{sign}{crores:.2f} CR".rstrip('0').rstrip('.')
    
    # Convert to lakhs (1 lakh = 100,000)
    elif abs_n >= 100000:
        lakhs = abs_n / 100000
        if lakhs >= 100:
            # For 100+ lakhs, show without decimal
            return f"{sign}{lakhs:.0f} Laks"
        else:
            # For less than 100 lakhs, show with decimals
            return f"{sign}{lakhs:.2f} Laks".rstrip('0').rstrip('.')
    
    # Convert to thousands (1 thousand = 1,000)
    elif abs_n >= 1000:
        thousands = abs_n / 1000
        if thousands >= 100:
            # For 100+ thousands, show without decimal
            return f"{sign}{thousands:.0f}K"
        else:
            # For less than 100 thousands, show with decimals if needed
            formatted = f"{sign}{thousands:.2f}K".rstrip('0').rstrip('.')
            # Remove trailing 'K.' if it ends up that way
            if formatted.endswith('.K'):
                formatted = formatted[:-2] + 'K'
            return formatted
    
    # For amounts less than 1000, just return the number as is
    else:
        return f"{sign}{abs_n}"