# Supported indices
SUPPORTED_INDICES = {
    "NIFTY": "NIFTY",
    "BANKNIFTY": "BANKNIFTY",
    "SENSEX": "SENSEX",
}

# Trading strategies
TRADING_STRATEGIES = {
    "STRADDLESHIFT": "STRADDLESHIFT",
    "STRADDLE": "STRADDLE",
    "STRANGLE": "STRANGLE",
    "BUYHEDGE": "BUYHEDGE",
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

# Configuration constants
DISPLAY_INTERVAL = 300  # Display PnL every 5 minutes
CLEANUP_INTERVAL = 900  # Cleanup every 15 minutes (reduced frequency)
LIMIT_DISPLAY_INTERVAL = 120  # Display limits every 2 minutes