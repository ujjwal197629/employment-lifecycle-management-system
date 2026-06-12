import requests

sms_token = "677f05205cc2dd60a83bc058a956805a0fc47aad2ed7ecc23c195634dfbb376c"

res = requests.get(
    "https://sms.aakashsms.com/sms/v3/send/?auth_token={}&to={}&text={}".format(
        sms_token, "9845663478", "Hello There."
    )
)

print(res.text)
