from pyfcm import FCMNotification
from apps.users.models import FcmToken


class FCMMessaging:
    def __init__(self):
        self.push_service = FCMNotification(
            api_key="AIzaSyBWB9XadY_MfVAXBSjHJtj8eE0p_el3c4U"
        )

    def send_message(self, title, body, token):
        message_title = title
        message_body = body
        result = self.push_service.notify_single_device(
            registration_id=token,
            message_title=message_title,
            message_body=message_body,
        )
        # import ipdb; ipdb.set_trace()
        print(result)

    def send_message_to_all(self, title, body):
        tokens = FcmToken.objects.all()
        for token in tokens:
            self.send_message(title, body, token.token)
