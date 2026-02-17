# This program is used to run multiple algos. # Author: Sudhakara Reddy # Contact: sudhakar19.6@gmail.com
from NorenRestApiPy.NorenApi import NorenApi
from colorama import Fore, Style
from datetime import datetime
import time
import os
import pandas
import yaml
import sys
import pyotp
import locale


class ShoonyaApiPy(NorenApi):
    def __init__(self):
        super().__init__(host='https://api.shoonya.com/NorenWClientTP/',
                         websocket='wss://api.shoonya.com/NorenWSTP/')
        self.api = self


broker = ShoonyaApiPy()


class LogPrinter:
    def __init__(self):
        self.log_list = []

    def add_log(self, ip_message):
        now = datetime.now()
        ls_log = {
            'date': now.strftime("%d/%m/%Y"),
            'time': now.strftime("%H:%M:%S"),
            'message': ip_message
        }
        self.log_list.append(ls_log)

    def print(self, ip_color, ip_concatenate, ip_add_log=True, *ip_messages):
        ip_print = ' '.join(str(msg) for msg in ip_messages if msg is not None)

        if ip_concatenate:
            print(f'{ip_color}{ip_print}{Style.RESET_ALL}')
            if ip_add_log:
                self.add_log(ip_print)
        else:
            for msg in ip_messages:
                if msg is not None:
                    print(f'{ip_color}{msg}{Style.RESET_ALL}')
                    if ip_add_log:
                        self.add_log(str(msg))

    def black(self, ip_concatenate, *ip_messages, ip_add_log=True):
        self.print(Fore.BLACK, ip_concatenate, *ip_messages, ip_add_log=ip_add_log)

    def blue(self, ip_concatenate, *ip_messages, ip_add_log=True):
        self.print(Fore.BLUE, ip_concatenate, *ip_messages, ip_add_log=ip_add_log)

    def cyan(self, ip_concatenate, *ip_messages, ip_add_log=True):
        self.print(Fore.CYAN, ip_concatenate, *ip_messages, ip_add_log=ip_add_log)

    def green(self, ip_concatenate, *ip_messages, ip_add_log=True):
        self.print(Fore.GREEN, ip_concatenate, *ip_messages, ip_add_log=ip_add_log)

    def megenta(self, ip_concatenate, *ip_messages, ip_add_log=True):
        self.print(Fore.MAGENTA, ip_concatenate, *ip_messages, ip_add_log=ip_add_log)

    def red(self, ip_concatenate, *ip_messages, ip_add_log=True):
        self.print(Fore.RED, ip_concatenate, *ip_messages, ip_add_log=ip_add_log)

    def white(self, ip_concatenate, *ip_messages, ip_add_log=True):
        self.print(Fore.WHITE, ip_concatenate, *ip_messages, ip_add_log=ip_add_log)

    def yellow(self, ip_concatenate, *ip_messages, ip_add_log=True):
        self.print(Fore.YELLOW, ip_concatenate, *ip_messages, ip_add_log=ip_add_log)

    def black_ex(self, ip_concatenate, *ip_messages, ip_add_log=True):
        self.print(Fore.LIGHTBLACK_EX, ip_concatenate, *ip_messages, ip_add_log=ip_add_log)

    def blue_ex(self, ip_concatenate, *ip_messages, ip_add_log=True):
        self.print(Fore.LIGHTBLUE_EX, ip_concatenate, *ip_messages, ip_add_log=ip_add_log)

    def cyan_ex(self, ip_concatenate, *ip_messages, ip_add_log=True):
        self.print(Fore.LIGHTCYAN_EX, ip_concatenate, *ip_messages, ip_add_log=ip_add_log)

    def green_ex(self, ip_concatenate, *ip_messages, ip_add_log=True):
        self.print(Fore.LIGHTGREEN_EX, ip_concatenate, *ip_messages, ip_add_log=ip_add_log)

    def megenta_ex(self, ip_concatenate, *ip_messages, ip_add_log=True):
        self.print(Fore.LIGHTMAGENTA_EX, ip_concatenate, *ip_messages, ip_add_log=ip_add_log)

    def red_ex(self, ip_concatenate, *ip_messages, ip_add_log=True):
        self.print(Fore.LIGHTRED_EX, ip_concatenate, *ip_messages, ip_add_log=ip_add_log)

    def white_ex(self, ip_concatenate, *ip_messages, ip_add_log=True):
        self.print(Fore.LIGHTWHITE_EX, ip_concatenate, *ip_messages, ip_add_log=ip_add_log)

    def yellow_ex(self, ip_concatenate, *ip_messages, ip_add_log=True):
        self.print(Fore.LIGHTYELLOW_EX, ip_concatenate, *ip_messages, ip_add_log=ip_add_log)

    def log_printc(self, ip_color, *ip_messages):
        self.print(ip_color, True, True, *ip_messages)

    def log_printi(self, ip_color, *ip_messages):
        self.print(ip_color, False, True, *ip_messages)

    def printc(self, ip_color, *ip_messages):
        self.print(ip_color, True, False, *ip_messages)

    def printi(self, ip_color, *ip_messages):
        self.print(ip_color, False, False, *ip_messages)

    def excel(self):
        if not self.log_list:
            return  # No need to write an empty log
        current_directory = os.getcwd()
        log_folder = "Log"
        lv_directory = os.path.join(current_directory, log_folder)
        os.makedirs(lv_directory, exist_ok=True)
        lv_file = os.path.join(lv_directory,
                               f'{os.path.basename(__file__)[:-3]}_{datetime.now().strftime("%Y%m%d%H%M%S")}.xlsx')
        lt_excel_content = pandas.DataFrame(self.log_list)
        lt_excel_content.to_excel(lv_file, index=False)


log = LogPrinter()


def start_algo():
    log.printi(Fore.LIGHTCYAN_EX, "Press key 0 to set session.", None)

    while True:
        start_algo_input = input()
        if start_algo_input.upper() == '0':
            return


def fm_two_decimal(ip_amount):
    try:
        lv_amount = float(ip_amount)
        lv_amount = round((lv_amount * 1000 / 1000), 2)
        lv_amount = round(lv_amount * 20) / 20
        return lv_amount
    except ValueError:
        log.log_printc(Fore.LIGHTRED_EX, "Send a valid number. ", ip_amount)
        return None


def commas(amount):
    # Set the locale to Indian English
    locale.setlocale(locale.LC_NUMERIC, 'en_IN')

    # Format the number using Indian notation
    indian_notation = locale.format_string('%d', amount, grouping=True)

    return indian_notation


class BrokerApi:
    def __init__(self):
        # Get the directory where this script is located
        script_dir = os.path.dirname(os.path.abspath(__file__))
        self.credential_file = os.path.join(script_dir, "credentials.yml")
        self.session_file = os.path.join(script_dir, "set_session.yml")
        self.credential = {}
        self.login = {}
        self.cash_coll = None
        self.collateral = None
        self.marginused = None
        self.cash = None
        self.non_cash = None
        self.cash_com = None
        self.tot_margin = None
        self.avail_margin = None
        self.excess_non_cash = None
        self.used_per = None
        self.avail_per = None
        self.limits = {}

    def load_credentials(self):
        # Try multiple possible locations
        possible_paths = [
            self.credential_file,  # Current working directory
            os.path.join(os.path.dirname(__file__), self.credential_file),  # Script directory
            os.path.join(os.path.dirname(os.path.abspath(__file__)), self.credential_file)  # Absolute script directory
        ]
        
        credential_path = None
        for path in possible_paths:
            if os.path.exists(path):
                credential_path = path
                break
        
        if not credential_path:
            log.red(True, f"Credentials file not found in any of these locations:")
            for path in possible_paths:
                log.red(True, f"  - {os.path.abspath(path)}")
            raise FileNotFoundError(f"Credentials file not found: {self.credential_file}")

        try:
            with open(credential_path) as alias_credential_file:
                self.credential = yaml.load(alias_credential_file, Loader=yaml.FullLoader)
        except Exception as alias_open_file_error:
            log.printi(Fore.LIGHTRED_EX, "File opening error ", credential_path, " ",
                       alias_open_file_error, " ALGO is exited")
            sys.exit(1)

    def login_broker(self):

        try:
            self.login = broker.login(
                userid=self.credential.get('USER'),
                password=self.credential.get('PWD'),
                twoFA=pyotp.TOTP(self.credential.get('TOTP_KEY')).now(),
                vendor_code=self.credential.get('vc'),
                api_secret=self.credential.get('API_KEY'),
                imei=self.credential.get('imei')
            )

            if self.login is None:
                log.printc(Fore.LIGHTRED_EX, "Broker login is return None. Check credentials")
                sys.exit(1)
            else:
                log.printc(Fore.LIGHTGREEN_EX, "Broker login is connected for user : ",
                           self.credential.get('USER'))
        except Exception as alias_ShoonyaApiPy_login:
            log.printc(Fore.LIGHTRED_EX, "Error at Broker Login  for user : ", self.credential.get('USER'),
                       alias_ShoonyaApiPy_login, " ALGO is exited.")
            sys.exit(1)

    def save_user_token(self):
        try:
            ls_user_token = {
                'userid': self.credential.get('USER'),
                'password': self.credential.get('PWD'),
                'usertoken': self.login.get('susertoken'),
                'date': datetime.now().strftime("%d/%m/%Y"),
                'time': datetime.now().strftime("%H:%M:%S"),
                'name': self.login.get('uname')
            }
            with open(self.session_file, 'w') as file_cursor:
                yaml.dump(ls_user_token, file_cursor, default_flow_style=False)
            log.printc(Fore.LIGHTGREEN_EX, "Token file ", self.session_file, " is generated successfully.",
                       "Please start main ALGO.")

        except Exception as alias_open_file_error:
            log.printc(Fore.LIGHTRED_EX, "File open error", self.session_file, " ", alias_open_file_error,
                       " ALGO is exited.")
            sys.exit(1)

    def get_limit_fno(self):
        lv_index = 0
        while True:
            try:
                self.limits = broker.get_limits(segment='FO')
                if self.limits is None:
                    lv_index = lv_index + 1
                    log.log_printc(Fore.LIGHTRED_EX, "get_limits() returned None.", " Re-trying .....:",
                                   lv_index)
                    time.sleep(1)
                else:
                    self.cash_coll = int(float(self.limits.get('cash_coll', 0)))
                    self.collateral = int(float(self.limits.get('collateral', 0)))
                    self.marginused = int(float(self.limits.get('marginused', 0)))
                    self.cash = int(float(self.limits.get('cash', 0)))
                    self.non_cash = self.collateral - self.cash_coll
                    self.cash_com = self.cash + self.cash_coll
                    self.excess_non_cash = self.non_cash - self.cash_com
                    if self.cash_com < self.non_cash:
                        self.tot_margin = 2 * self.cash_com
                    else:
                        self.tot_margin = self.cash_com + self.non_cash
                    self.avail_margin = self.tot_margin - self.marginused
                    self.used_per = fm_two_decimal(self.marginused * 100 / self.tot_margin)
                    self.avail_per = fm_two_decimal(self.avail_margin * 100 / self.tot_margin)
                    log.printc(Fore.LIGHTWHITE_EX, " Available Margin % : ", self.avail_per, " | ",
                               " Used Margin % : ", self.used_per, " | ", " Available Margin : ",
                               commas(self.avail_margin), " | ", " Used Margin : ", commas(self.marginused)
                               )
                    log.printc(Fore.LIGHTWHITE_EX, " Available Cash : ", commas(self.cash), " | ",
                               " Liquid Funds : ", commas(self.cash_coll), " | ", " Cash Component : ",
                               commas(self.cash_com), " | ", " Non-Cash Component : ", commas(self.non_cash))
                    log.printc(Fore.LIGHTWHITE_EX, " Total Margin : ", commas(self.tot_margin), " | ",
                               "Stock Collateral : ", commas(self.collateral), " | ", " Excess Non-Cash Component : ",
                               commas(self.excess_non_cash))
                    return
            except Exception as alias_get_limits:
                log.log_printc(Fore.LIGHTRED_EX, "get_limits() returned None. ", alias_get_limits,
                               "Re-trying .....:", lv_index)
                time.sleep(1)

    def generate_session(self):

        self.load_credentials()
        if not self.credential:
            return
        self.login_broker()
        if not self.login:
            return
        self.save_user_token()
        self.get_limit_fno()


# Main start
# start_algo()
BrokerApi().generate_session()
