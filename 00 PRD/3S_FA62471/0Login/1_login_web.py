import os
import sys
import time
import pyotp
import pyautogui
import yaml

# Function to load credentials from the YAML file
def load_credentials():
    """
    Load user credentials from 'credentials.yml'.
    """
    # Use the executable (caller) directory only — credentials.yml must be next to the main program
    try:
        caller = sys.argv[0] if len(sys.argv) > 0 else ''
        caller_dir = os.path.dirname(os.path.abspath(caller)) if caller else os.getcwd()
    except Exception:
        caller_dir = os.getcwd()

    cred_path = os.path.join(caller_dir, 'credentials.yml')
    if not cred_path:
        print("Error: 'credentials.yml' not found. Please create the file with your login details.")
        sys.exit(1)

    try:
        with open(cred_path, 'r') as file:
            data = yaml.safe_load(file)
    except yaml.YAMLError as e:
        print(f"Error parsing '{cred_path}': {e}")
        sys.exit(1)

    # Normalize common keys to expected names (PWD, TOTP_KEY)
    if not isinstance(data, dict):
        print(f"Invalid credentials format in {cred_path}")
        sys.exit(1)

    # If keys exist in alternate forms, map them
    normalized = {}
    for k, v in data.items():
        kn = k.strip().upper()
        normalized[kn] = v

    # Inform which file was used
    print(f"Using credentials from: {cred_path}")
    return normalized

# Function to perform the auto-login
def auto_login():
    # Load credentials from YAML file
    creds = load_credentials()
    password = creds.get("PWD", "")
    totp_key = creds.get("TOTP_KEY", "")

    # Validate credentials
    if not password or not totp_key:
        print("Error: Missing password or totp in 'credentials.yml'.")
        exit()

    print("Move to web login page and cursor is already in the Password field... System waits for 3 seconds...")
    time.sleep(8)

    pyautogui.write(password)

    time.sleep(3)

    totp = pyotp.TOTP(totp_key).now()

    pyautogui.write(totp)

    time.sleep(3)
    pyautogui.press("enter")

    time.sleep(2)
    pyautogui.press("enter")

    time.sleep(2)
    pyautogui.press("enter")

    print("Login details submitted!")

# Run the auto login
if __name__ == "__main__":
    auto_login()
