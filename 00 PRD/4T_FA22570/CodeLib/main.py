# Third-party libraries
import yaml
import os
import time
from NorenRestApiPy.NorenApi import NorenApi
from datetime import datetime, time as dt_time

# Internal trading system modules
from CodeLib.files import load_strategies, set_api_session
from CodeLib.api_limits import show_limit
from CodeLib.utility_print import print_highlight, print_line, print_space, print_star, print_warning, print_error, print_header
from CodeLib.main_strategies import process_strategies

from typing import Dict, Any, List


class ApiClImp(NorenApi):
    
    def __init__(self):
        """Initialize API connection to Shoonya trading platform."""
        super().__init__(
            host='https://api.shoonya.com/NorenWClientTP/',
            websocket='wss://api.shoonya.com/NorenWSTP/'
        )
        
        # Load username from credentials
        base_dir = os.path.dirname(os.path.abspath(__file__))
        base_dir = os.path.dirname(base_dir)
        cred_file = os.path.join(base_dir, '0Login', 'set_session.yml')
        with open(cred_file, 'r') as f:
            creds = yaml.safe_load(f)
        self._user_name = creds['name']
        self._user_id = creds['userid']
    
    @property
    def username(self):
        """Get the username."""
        user = self._user_name + "[" + self._user_id + "]"
        return user




def main():

    try:
        # Display system header
        print_header("AUTOMATED OPTIONS TRADING SYSTEM designed by Sudhakara Reddy sudhakar19.6@gmail.com")
        print_star()

        # Initialize trading API
        api = ApiClImp()
        
        # Establish API session and verify connection
        set_api_session(api)
        print_line()
        print_space()

        # Get trading limits and account information
        show_limit(api)
        print_line()
        print_space()

        # Load trading strategies from configuration
        strategies = load_strategies()
        if not strategies:
            print_error("No strategies found. Please check your strategy configuration.")
            return
        print_line()
        print_space()         
        #print_highlight("Press any Key to continue with strategies execution...")
        #input()

        # Wait until market start time 09:15:00
        target_time = dt_time(0, 1, 0)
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

