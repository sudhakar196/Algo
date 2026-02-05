# Third-party libraries
from colorama import init

# Internal trading system modules
from CodeLib.utility_print import clear_terminal
from CodeLib.main import main

# Initialize colorama for colored terminal output
init(autoreset=True)

if __name__ == '__main__':
    # Clear terminal screen
    clear_terminal()
    
    main()
