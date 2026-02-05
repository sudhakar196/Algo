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
        # Get the directory of the current script
        script_dir = os.path.dirname(os.path.abspath(__file__))
        cred_path = os.path.join(script_dir, "credentials.yml")
        with open(cred_path, "r") as file:
            return yaml.safe_load(file)
    except FileNotFoundError:
        print(f"Error: 'credentials.yml' not found at {cred_path}. Please create the file with your login details.")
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
    print("Switching to the IKBR application window...")
    time.sleep(10)  # Allow time for the application to load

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

    # Launch the Flat Trade application
    launch_application(app_path)
    time.sleep(10)
    # Automate typing the Password
    pyautogui.write(userid)
    time.sleep(1)
    pyautogui.press("tab")  # Move to the TOTP field
    time.sleep(1)
    pyautogui.write(password)
    time.sleep(1)

    pyautogui.press("enter")

    print("Login details submitted!")

# Main function
if __name__ == "__main__":
    try:
        auto_login()
    except Exception as e:
        print(f"An error occurred: {e}")
