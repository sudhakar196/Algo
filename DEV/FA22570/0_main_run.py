
import os, sys
# Ensure parent folder is on sys.path so sibling `CodeLib` package is importable
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from CodeLib.main import main
if __name__ == '__main__':
    # Clear terminal screen
    os.system('cls')
    # Run the main function
    main()





