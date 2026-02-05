from typing import Any, Iterable, List, Mapping, Optional
from colorama import Fore, Back, Style, init as colorama_init
from datetime import datetime
from tabulate import tabulate
import os
from .utility_functions import safe_to_float, safe_to_int

# Initialize colorama for terminal color support (autoreset keeps colors tidy)
colorama_init(autoreset=True)


def clear_terminal() -> None:
    """Clear the terminal screen (cross-platform)."""
    os.system('cls' if os.name == 'nt' else 'clear')


def _print(prefix: str, message: str, color: str = Fore.WHITE, end: str = "\n") -> None:
    """Internal helper to print colored messages with a short prefix.

    Args:
        prefix: Short symbol or text prefix (e.g., '✓', 'ℹ').
        message: Main message text.
        color: Fore color to apply to the message text.
        end: Print end character (default newline).
    """
    print(f"{color}{prefix} {message}{Style.RESET_ALL}", end=end)


def print_success(message: str) -> None:
    """Green success message with checkmark."""
    _print('✓', message, Fore.GREEN)


def print_info(message: str) -> None:
    """Cyan informational message."""
    _print('ℹ', message, Fore.CYAN)


def print_warning(message: str) -> None:
    """Yellow warning message prefixed with 'WARNING'."""
    _print('⚠', f"WARNING: {message}", Fore.YELLOW)


def print_error(message: str) -> None:
    """Red error message prefixed with 'ERROR'."""
    _print('✗', f"ERROR: {message}", Fore.RED)


def print_header(message: str) -> None:
    """Print a compact header with blue background and white text."""
    print(f"{Back.BLUE}{Fore.WHITE} {message} {Style.RESET_ALL}")


def print_highlight(message: str) -> None:
    """Magenta highlight for notable messages."""
    _print('★', message, Fore.MAGENTA)


def print_data(label: str, value: Any, color: str = Fore.WHITE) -> None:
    """Print label and value; label is shown in dim blue and value colored as requested."""
    label_str = f"{Fore.BLUE}{label}:{Style.RESET_ALL}"
    print(f"{label_str} {color}{value}{Style.RESET_ALL}")


def print_progress(message: str, elapsed_time: Optional[float] = None) -> None:
    """Show progress message; when elapsed_time provided show completed timing in green."""
    if elapsed_time is not None:
        _print('⏱', f"{message} (completed in {elapsed_time:.2f}s)", Fore.GREEN)
    else:
        _print('⏳', f"{message}...", Fore.YELLOW)


def print_strategy(strategy_name: str) -> None:
    """Print an emphasized strategy execution banner in magenta background."""
    print(f"{Back.MAGENTA}{Fore.WHITE} EXECUTING STRATEGY: {strategy_name.upper()} {Style.RESET_ALL}")


def print_pnl_amount(pnl_value: Optional[float]) -> str:
    """Return a PnL string colored green for profit, red for loss, white for zero/invalid."""
    try:
        val = float(pnl_value)
    except (TypeError, ValueError):
        return f"{Fore.WHITE}0.00{Style.RESET_ALL}"

    if val > 0:
        return f"{Fore.GREEN}+{val:.2f}{Style.RESET_ALL}"
    if val < 0:
        return f"{Fore.RED}{val:.2f}{Style.RESET_ALL}"
    return f"{Fore.WHITE}{val:.2f}{Style.RESET_ALL}"


def print_amount_indian_wirds(amount: Any) -> str:
    """Return a compact human-friendly string using CR (crore), Laks (lakh), K (thousand).

    Non-numeric inputs are returned as str(amount).
    """
    try:
        n = int(amount)
    except (ValueError, TypeError):
        return str(amount)

    abs_n = abs(n)
    sign = '-' if n < 0 else ''

    if abs_n >= 10_000_000:  # crores
        crores = abs_n / 10_000_000
        fmt = f"{crores:.2f}" if crores < 100 else f"{crores:.0f}"
        return f"{sign}{fmt.rstrip('0').rstrip('.')} CR"

    if abs_n >= 100_000:  # lakhs
        lakhs = abs_n / 100_000
        fmt = f"{lakhs:.2f}" if lakhs < 100 else f"{lakhs:.0f}"
        return f"{sign}{fmt.rstrip('0').rstrip('.')} Laks"

    if abs_n >= 1_000:  # thousands
        thousands = abs_n / 1_000
        fmt = f"{thousands:.2f}" if thousands < 100 else f"{thousands:.0f}"
        return f"{sign}{fmt.rstrip('0').rstrip('.')}K"

    return f"{sign}{abs_n}"


def print_strategies(strategies: Iterable[Mapping[str, Any]]) -> None:
    """Display a table of strategy records (iterable of dict-like mappings).

    The function is defensive: missing keys are shown as empty strings.
    """
    columns = [
        'strategy_number',
        'index_name',
        'trade_lot_size',
        'strategy_name',
        'sell_premium_at',
        'trade_stop_loss',
        'trade_start_time',
        'trade_end_time',
    ]

    rows: List[List[Any]] = [[row.get(col, '') for col in columns] for row in strategies]

    # Print the table using a light white color for the grid and reset afterwards
    print(Fore.LIGHTWHITE_EX)
    print(tabulate(rows, headers=[c.replace('_', ' ').title() for c in columns],
                   tablefmt="fancy_grid", numalign="center", stralign="center"))
    print(Style.RESET_ALL)


def print_closed_strategies(closed_strategies: Iterable[Mapping[str, Any]]) -> None:
    """Print header and a table for closed strategies with a timestamp."""
    print(Fore.LIGHTCYAN_EX + "\n[All strategies closed. Displaying closed trades:]" + Style.RESET_ALL)
    now_str = datetime.now().strftime('%H:%M:%S')
    print(Fore.LIGHTCYAN_EX + f"\n[Closed Trades Table Display at {now_str}]" + Style.RESET_ALL)
    print_strategies(closed_strategies)


def print_strategies_at_interval(strategies: Iterable[Mapping[str, Any]],
                                   closed_strategies: Optional[Iterable[Mapping[str, Any]]] = None) -> None:
    """Display active strategies and optionally closed strategies with timestamps."""
    now_str = datetime.now().strftime('%H:%M:%S')
    print(Fore.YELLOW + f"\n[Active Strategies Table Display at {now_str}]" + Style.RESET_ALL)
    print_strategies(strategies)
    if closed_strategies:
        print(Fore.LIGHTCYAN_EX + f"\n[Closed Strategies Table Display at {now_str}]" + Style.RESET_ALL)
        print_strategies(closed_strategies)


def format_to_two_decimal(value) -> str:
    """
    Convert string or numeric value to formatted string with two decimal places.
    
    Args:
        value: Input value (string, int, float, or None)
        
    Returns:
        String formatted to two decimal places
        
    Examples:
        format_to_two_decimal("123.456") -> "123.46"
        format_to_two_decimal("123") -> "123.00"
        format_to_two_decimal(123.456) -> "123.46"
        format_to_two_decimal(None) -> "0.00"
        format_to_two_decimal("") -> "0.00"
        format_to_two_decimal("invalid") -> "0.00"
    """
    try:
        # Handle None or empty values
        if value is None or value == "":
            return "0.00"
        
        # Convert to float first, then format to 2 decimal places
        float_value = float(value)
        return f"{float_value:.2f}"
        
    except (ValueError, TypeError):
        # Return "0.00" for invalid inputs
        return "0.00"


def format_to_upper_integer(value) -> int:
    """
    Convert string or numeric value to nearest upside integer (always rounds up).
    
    Args:
        value: Input value (string, int, float, or None)
        
    Returns:
        Integer rounded to nearest upside (ceiling)
        
    Examples:
        format_to_upper_integer("123.1") -> 124
        format_to_upper_integer("123.9") -> 124
        format_to_upper_integer(123.0) -> 123
        format_to_upper_integer(123.456) -> 124
        format_to_upper_integer(None) -> 0
        format_to_upper_integer("") -> 0
        format_to_upper_integer("invalid") -> 0
    """
    import math
    
    try:
        # Handle None or empty values
        if value is None or value == "":
            return 0
        
        # Convert to float first, then round up using ceiling
        float_value = float(value)
        return math.ceil(float_value)
        
    except (ValueError, TypeError):
        # Return 0 for invalid inputs
        return 0


