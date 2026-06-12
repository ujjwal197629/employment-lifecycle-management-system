import requests
from django.conf import settings


class SMS:
    SMS_URL = "https://sms.aakashsms.com/sms/v3/send/"

    def __init__(self, phone_numbers: list, message: str):
        self.auth_token = settings.SMS_TOKEN
        self.phone_numbers = phone_numbers
        self.message = message

    def get_query_params(self):
        # phone_numbers = self.phone_numbers.join(",")
        phone_numbers = (",").join(self.phone_numbers)
        qstring = "auth_token={}&to={}&text={}".format(
            self.auth_token, phone_numbers, self.get_hashed_message()
        )
        return qstring
    
    def get_hashed_message(self):
        return "{} {}".format(self.message, settings.SMS_HASH)

    def send(self):
        request_url = self.SMS_URL + "?" + self.get_query_params()
        res = requests.get(request_url)
        print("Response: ", res._content)
        print(f"Sending SMS to {self.phone_numbers}: {self.get_hashed_message()}")
