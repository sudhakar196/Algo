import time
import pyotp
import pyautogui
import yaml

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
    time.sleep(5)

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
