import sys
from colorama import Fore, Style
from datetime import datetime
import time
from CodeLib.utility_print import (
    print_amount_indian_style, print_error, print_header,
    print_data, print_line, print_progress, print_success
)
from CodeLib.utility_functions import safe_to_int, safe_to_float


def show_limit(api, display=0):
    start_time = time.time()  # Start timer for performance measurement
    try:
        # Fetch margin and collateral limits from API
        limits = api.get_limits(segment='FO')
        if limits is None:
            print_error("get_limits() returned None.")
            if display == 0:
                 sys.exit(1)
            else:     
                return 0
           
        if limits.get('stat') == 'Not_Ok':
            print_error(f"get_limits() returned error: {limits['emsg']}")
            if display == 0:
                 sys.exit(1)
            else:     
                return 0
        
       
        # Cash balance
        cash = safe_to_int(limits.get('cash', 0), 0)
        cash = cash + safe_to_int(limits.get('payin', 0), 0)
        cash = cash + safe_to_int(limits.get('unclearedcash', 0), 0)
        cash = cash - safe_to_int(limits.get('payout', 0), 0)
        
        # Cash collateral
        cash_coll = safe_to_int(limits.get('cash_coll', 0), 0)

        # Total cash collateral
        cash_coll_total = cash_coll

        # Total collateral
        collateral = safe_to_int(limits.get('collateral', 0), 0)

        # Margin used
        margin_used = safe_to_int(limits.get('marginused', 0), 0)

        brokerage = safe_to_int(limits.get('brokerage', 0), 0)

        # Non-cash collateral
        non_cash_coll = collateral - cash_coll_total

        # Cash component for margin
        cash_component = cash + cash_coll_total

        # Calculate total margin as per exchange rules
        total_margin = 2 * cash_component if cash_component < non_cash_coll else cash_component + non_cash_coll

        # Margin available for trading
        available_margin = total_margin - margin_used

        # Current time for display
        current_time = datetime.now().strftime("%H:%M:%S")

        # Calculate margin usage percentages
        margin_used_pct = (margin_used / total_margin * 100) if total_margin else 0
        remaining_margin_pct = (available_margin / total_margin * 100) if total_margin else 0

        # Excess cash component (Cash Collateral - Non-Cash Collateral)
        excess_cash_component = cash_coll_total - non_cash_coll

        # Get raw margin percentage from API
        raw_margin_used_pct = safe_to_float(limits.get('margincurper', 0))

        # Print margin details based on display format
        if display == 1:
            # Compact format with | separator in yellow
            values = [
                f"Time: {current_time}",
                f"Available: {print_amount_indian_style(available_margin)}",
                f"Remain%: {remaining_margin_pct:.1f}%",
                f"Used: {print_amount_indian_style(margin_used)}",
                f"Used%: {raw_margin_used_pct:.1f}%",
                f"Trading Cost: {print_amount_indian_style(brokerage)}",
                f"User: {api.username}",
            ]
            
            print(Fore.YELLOW + " | ".join(values) + Style.RESET_ALL)

            return available_margin
        
        elif display == 2:
            
            return available_margin

        else:

            # Detailed format line by line
            print_header(f"Margin Details at {current_time}")
            print_success(f"API connection established successfully for user {api.username}.")
            
            values = [
               f"{Fore.LIGHTBLUE_EX}Shoonya Total Collateral : {Style.RESET_ALL} {Fore.WHITE}{print_amount_indian_style(collateral)}{Style.RESET_ALL}",
               f"{Fore.LIGHTBLUE_EX}Cal.Non-Cash Collateral : {Style.RESET_ALL} {Fore.WHITE}{print_amount_indian_style(non_cash_coll)}{Style.RESET_ALL}",
               f"{Fore.LIGHTBLUE_EX}Shoonya Cash Collateral : {Style.RESET_ALL} {Fore.WHITE}{print_amount_indian_style(cash_coll)}{Style.RESET_ALL}",
               f"{Fore.LIGHTBLUE_EX}Cal.Cash : {Style.RESET_ALL} {Fore.WHITE}{print_amount_indian_style(cash)}{Style.RESET_ALL}"
            ]
            print(Fore.YELLOW + " | ".join(values) + Style.RESET_ALL)
            
            values = [
               f"{Fore.LIGHTBLUE_EX}Trade Cash Component : {Style.RESET_ALL} {Fore.WHITE}{print_amount_indian_style(cash_component)}{Style.RESET_ALL}",
               f"{Fore.LIGHTBLUE_EX}Excess Cash Component : {Style.RESET_ALL} {Fore.WHITE}{print_amount_indian_style(excess_cash_component)}{Style.RESET_ALL}",
               f"{Fore.LIGHTBLUE_EX}Cal.Margin : {Style.RESET_ALL} {Fore.WHITE}{print_amount_indian_style(total_margin)}{Style.RESET_ALL}",
               f"{Fore.LIGHTBLUE_EX}Shoonya Used Margin : {Style.RESET_ALL} {Fore.WHITE}{print_amount_indian_style(margin_used)}{Style.RESET_ALL}"
            ]
            print(Fore.YELLOW + " | ".join(values) + Style.RESET_ALL) 

            values = [
                f"{Fore.LIGHTBLUE_EX}Shoonya Used Margin % : {Style.RESET_ALL} {Fore.WHITE}{raw_margin_used_pct:.2f}%{Style.RESET_ALL}",
                f"{Fore.LIGHTBLUE_EX}Cal.Margin Used % : {Style.RESET_ALL} {Fore.WHITE}{margin_used_pct:.2f}%{Style.RESET_ALL}",
                f"{Fore.LIGHTBLUE_EX}Cal.Remaining Margin % : {Style.RESET_ALL} {Fore.WHITE}{remaining_margin_pct:.2f}%{Style.RESET_ALL}",
            ]

            print(Fore.YELLOW + " | ".join(values) + Style.RESET_ALL)
           
        end_time = time.time()
        print_progress(f"Time taken for show_limit", end_time - start_time)
        print_data("Available Margin", print_amount_indian_style(available_margin))
        return available_margin
    except Exception as e:
        # Handle and display any errors
        print(Fore.RED + f"get_limits() generated error: {e}" + Style.RESET_ALL)


