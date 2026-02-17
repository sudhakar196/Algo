import os
import sys
import time
import yaml
from datetime import datetime, time as dt_time
from NorenRestApiPy.NorenApi import NorenApi
from CodeLib.constants import API_HOST, API_WEBSOCKET
from colorama import init

# Internal trading system modules
from CodeLib.files import load_strategies, set_api_session
from CodeLib.api_limits import show_limit
from CodeLib.utility_print import print_header_star, print_highlight, print_line_space, print_warning, print_error
from CodeLib.main_strategies import process_strategies
from CodeLib.constants import LOGIN_DIR, SESSION_FILE

# Initialize colorama for colored terminal output
init(autoreset=True)

class ApiClImp(NorenApi):
    
    def __init__(self):
        """Initialize API connection to Shoonya trading platform."""
        super().__init__(
            host=API_HOST,
            websocket=API_WEBSOCKET,
        )
        
        # Load credentials from caller directory's 0Login/set_session.yml
        caller_script = sys.argv[0] if len(sys.argv) > 0 else ''
        caller_dir = os.path.dirname(os.path.abspath(caller_script)) if caller_script else os.getcwd()
        cred_file = os.path.join(caller_dir, LOGIN_DIR, SESSION_FILE)
        
        if not os.path.exists(cred_file):
            raise FileNotFoundError(f"Could not find credentials file: {cred_file}")

        with open(cred_file, 'r') as f:
            creds = yaml.safe_load(f) or {}
        self._user_name = creds.get('name', '')
        self._user_id = creds.get('userid', '')
    
    @property
    def username(self):
        """Get the username."""
        return f"{self._user_name}[{self._user_id}]"


def main():

    try:
        # Display system header
        print_header_star(f"\t\t\tAUTOMATED OPTIONS TRADING SYSTEM designed by Sudhakara Reddy sudhakar19.6@gmail.com")

        # Initialize trading API
        api = ApiClImp()
        
        # Establish API session and verify connection
        set_api_session(api)

        # Get trading limits and account information
        show_limit(api)

        # Load trading strategies from configuration
        strategies = load_strategies(api)
        if not strategies:
            print_error("No strategies found. Please check your strategy configuration.")
            return
        print_line_space()
        print_highlight("Press any Key to continue with strategies execution...")
        input()

        # Wait until market start time 09:15:00
        target_time = dt_time(0, 15, 0)
        now = datetime.now()
        target_datetime = datetime.combine(now.date(), target_time)
        if now < target_datetime:
            remaining = target_datetime - now
            while remaining.total_seconds() > 0:
                minutes = int(remaining.total_seconds() / 60)
                print_warning(f"Remaining minutes to market start: {minutes}")
                time.sleep(60)
                remaining = target_datetime - datetime.now()
        
        # Start main trading process
        process_strategies(api, strategies)
        
    except Exception as e:
        print_error(f"Fatal error in trading system: {e}")
        raise
