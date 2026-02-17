# Supported indices
SUPPORTED_INDICES = {
    "NIFTY": "NIFTY",
    "BANKNIFTY": "BANKNIFTY",
    "SENSEX": "SENSEX",
}

# Trading strategies
TRADING_STRATEGIES = {
    "STRADDLESHIFT": "STRADDLESHIFT",
    "STRADDLESELL": "STRADDLESELL",
    "STRANGLESELL": "STRANGLESELL",
    "STRANGLEBUY": "STRANGLEBUY",
}

# Exchange mappings
SPOT_EXCHANGES = {
    "NIFTY": "NSE",
    "BANKNIFTY": "NSE",
    "SENSEX": "BSE",
}

FNO_EXCHANGES = {
    "NIFTY": "NFO",
    "BANKNIFTY": "NFO",
    "SENSEX": "BFO",
}

# Symbol tokens
SYMBOL_TOKENS = {
    "NIFTY": "26000",
    "BANKNIFTY": "26009",
    "SENSEX": "1",
}

# Strike intervals
STRIKE_INTERVALS = {
    "NIFTY": 50,
    "BANKNIFTY": 100,
    "SENSEX": 100,
}

FREEZE_QUANTITIES = {
    "NIFTY": 1800,
    "BANKNIFTY": 900,
    "SENSEX": 1800,
}

# Configuration constants
DISPLAY_INTERVAL = 120  # Display PnL every 5 minutes
CLEANUP_INTERVAL = 900  # Cleanup every 15 minutes (reduced frequency)
LIMIT_DISPLAY_INTERVAL = 120  # Display limits every 2 minutes

# API endpoints
API_HOST = "https://api.shoonya.com/NorenWClientTP/"
API_WEBSOCKET = "wss://api.shoonya.com/NorenWSTP/"

# Credentials configuration
LOGIN_DIR = "0Login"
SESSION_FILE = "set_session.yml"