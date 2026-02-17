import pyotp
import yaml
import pyautogui
import subprocess
import time
import os
import sys

# Function to load credentials from the YAML file
def load_credentials():
    """
    Load user credentials from 'credentials.yml'.
    """
    try:
        caller = sys.argv[0] if len(sys.argv) > 0 else ''
        caller_dir = os.path.dirname(os.path.abspath(caller)) if caller else os.getcwd()
    except Exception:
        caller_dir = os.getcwd()

    cred_path = os.path.join(caller_dir, 'credentials.yml')
    if not os.path.exists(cred_path):
        print(f"Error: 'credentials.yml' not found at {cred_path}. Please create the file with your login details.")
        sys.exit(1)

    try:
        with open(cred_path, 'r') as file:
            data = yaml.safe_load(file)
    except yaml.YAMLError as e:
        print(f"Error parsing '{cred_path}': {e}")
        sys.exit(1)

    if not isinstance(data, dict):
        print(f"Invalid credentials format in {cred_path}")
        sys.exit(1)

    # Normalize keys to uppercase for consistent access
    normalized = {k.strip().upper(): v for k, v in data.items()}
    print(f"Using credentials from: {cred_path}")
    return normalized


# Function to generate the TOTP code
def generate_totp(totp_key):

    """
    Generate a time-based one-time password (TOTP) using the key.
    """
    totp = pyotp.TOTP(totp_key)
    return totp.now()

# Function to launch the Desktop Trade application
def launch_application(app_path):
    """
    Launch the Desktop Trade application using its file path.
    """
    if not os.path.exists(app_path):
        print(f"Error: Application not found at {app_path}.")
        exit()

    print(f"Launching Desktop Trade application from {app_path}...")
    subprocess.Popen(app_path, shell=True)
    print("Switching to the Desktop Trade application window...")
    time.sleep(8)  # Allow time for the application to load

# Function to perform the auto-login
def auto_login():
    """
    Automate the login process for the Desktop Trade desktop application.
    """
    # Load credentials
    creds = load_credentials()
    app_path = creds.get("APP_PATH", "")
    userid = creds.get("USER", "")
    password = creds.get("PWD", "")
    totp_key = creds.get("TOTP_KEY", "")

    # Validate credentials
    if not app_path or not userid or not password or not totp_key:
        print("Error: Missing APP_PATH, USER, PWD, or TOTP_KEY in 'credentials.yml'.")
        exit()

    # Launch the Flat Trade application
    launch_application(app_path)

    # Automate typing the Password
    pyautogui.write(password)
    time.sleep(1)
    pyautogui.press("tab")  # Move to the TOTP field
    time.sleep(1)

    # Generate TOTP
    totp = generate_totp(totp_key)
    time.sleep(1)
    # Automate typing the TOTP
    pyautogui.write(totp)
    time.sleep(1)
    pyautogui.press("enter")

    # Submit the form (e.g., press Enter)
    time.sleep(3)
    pyautogui.press("enter")
    time.sleep(2)
    pyautogui.press("enter")
    time.sleep(2)
    pyautogui.press("enter")
    print("Login details submitted!")

# Main function
if __name__ == "__main__":
    try:
        auto_login()
    except Exception as e:
        print(f"An error occurred: {e}")
