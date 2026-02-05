import pyotp
import yaml
import pyautogui
import subprocess
import time
import os

# Function to load credentials from the YAML file
def load_credentials():
    """
    Load user credentials from 'credentials.yml'.
    """
    try:
        with open("credentials.yml", "r") as file:
            return yaml.safe_load(file)
    except FileNotFoundError:
        print("Error: 'credentials.yml' not found. Please create the file with your login details.")
        exit()
    except yaml.YAMLError as e:
        print(f"Error parsing 'credentials.yml': {e}")
        exit()


# Function to generate the TOTP code
def generate_totp(totp_key):

    """
    Generate a time-based one-time password (TOTP) using the key.
    """
    totp = pyotp.TOTP(totp_key)
    return totp.now()

# Function to launch the Flat Trade application
def launch_application(app_path):
    """
    Launch the Flat Trade application using its file path.
    """
    if not os.path.exists(app_path):
        print(f"Error: Application not found at {app_path}.")
        exit()

    print(f"Launching Flat Trade application from {app_path}...")
    subprocess.Popen(app_path, shell=True)
    print("Switching to the Flat Trade application window...")
    time.sleep(8)  # Allow time for the application to load

# Function to perform the auto-login
def auto_login():
    """
    Automate the login process for the Flat Trade desktop application.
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
