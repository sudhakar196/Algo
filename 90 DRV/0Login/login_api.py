# This program is used to run multiple algos. # Author: Sudhakara Reddy # Contact: sudhakar19.6@gmail.com
from NorenRestApiPy.NorenApi import NorenApi

class ShoonyaApiPy(NorenApi):
    def __init__(self):
        super().__init__(host='https://api.shoonya.com/NorenWClientTP/',
                         websocket='wss://api.shoonya.com/NorenWSTP/')
        self.api = self


broker = ShoonyaApiPy()

cred = {
    'user': "FN170184",
    'pwd': "Barla@25",
    'factor2': "256RVFF37EURB24CF74456J7G3FAFK4L",
    'vc': 'FN170184_U',
    'apikey': "501bd9d348a79dde316a5b66b17b6ae5",
    'imei': 'abc1234'
}

ret = broker.login(userid = cred['user'], password = cred['pwd'], twoFA=cred['factor2'], vendor_code=cred['vc'], api_secret=cred['apikey'], imei=cred['imei'])

print("Login return code : ", ret)