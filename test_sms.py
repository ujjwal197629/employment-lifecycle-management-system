import requests
import os
import environ
env = environ.Env()
environ.Env.read_env(os.path.join(os.path.dirname(__file__), '.env'))

sms_token = env("SMS_TOKEN")

res = requests.get(
    "https://sms.aakashsms.com/sms/v3/send/?auth_token={}&to={}&text={}".format(
        sms_token, "9845663478", "Hello There."
    )
)

print(res.text)
