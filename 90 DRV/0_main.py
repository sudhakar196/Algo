"""
Automated Options Trading System - Main Entry Point

This module serves as the main controller for an automated options trading system
that interfaces with the Shoonya trading platform. It orchestrates the execution
of multiple trading strategies simultaneously.

Key Features:
- Strategy lifecycle management (start, manage, close)
- Real-time P&L tracking and display
- Automated order execution and monitoring
- Error handling and recovery mechanisms
- Memory optimization and cleanup routines

Author: Sudhakara Reddy - sudhakar19.6@gmail.com
Version: 1.0
"""

# Third-party libraries
from NorenRestApiPy.NorenApi import NorenApi
from colorama import init

# Internal trading system modules
from CodeLib.files import load_strategies, set_api_session
from CodeLib.api_limits import show_limit
from CodeLib.display_format import (
    clear_terminal, print_info, print_success, print_error, 
    print_warning, print_header, print_highlight
)
from CodeLib.trade_manage import process_strategies

# Initialize colorama for colored terminal output
init(autoreset=True)

class ApiClImp(NorenApi):
    """
    Implementation of NorenApi for Shoonya trading platform.
    
    This class extends the base NorenApi to connect to Shoonya's
    trading infrastructure with proper host and websocket endpoints.
    """
    
    def __init__(self):
        """Initialize API connection to Shoonya trading platform."""
        super().__init__(
            host='https://api.shoonya.com/NorenWClientTP/',
            websocket='wss://api.shoonya.com/NorenWSTP/'
        )

def main():
    """
    Main entry point for the automated trading system.
    
    Initializes API connection, loads strategies, and starts the trading loop.
    """
    try:
        # Display system header
        print_header("AUTOMATED OPTIONS TRADING SYSTEM")
        
        # Initialize trading API
        print_info("Initializing trading system...")
        api = ApiClImp()
        
        # Establish API session and verify connection
        print_info("Setting up API session...")
        set_api_session(api)
        
        # Get trading limits and account information
        print_info("Fetching account limits...")
        show_limit(api)
        
        # Wait for user confirmation before proceeding
        print_success("API connection established successfully!")
        
        # Load trading strategies from configuration
        print_info("Loading trading strategies...")
        strategies = load_strategies()
        
        if not strategies:
            print_error("No strategies found. Please check your strategy configuration.")
            return
            
        print_success(f"Loaded {len(strategies)} strategies successfully!")
        
        show_limit(api, display=1)
        print_highlight("Press Enter to continue with strategy execution...")
        input()

        # Start main trading process
        print_header("STARTING STRATEGY EXECUTION")
        process_strategies(api, strategies)
        
    except KeyboardInterrupt:
        print_warning("Trading system interrupted by user.")
    except Exception as e:
        print_error(f"Fatal error in trading system: {e}")
        raise

if __name__ == '__main__':
    # Clear terminal screen
    clear_terminal()
    
    main()
