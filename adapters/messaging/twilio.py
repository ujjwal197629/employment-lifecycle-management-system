from twilio.rest import Client
import os
import environ
env = environ.Env()
environ.Env.read_env(os.path.join(os.path.dirname(__file__), '.env'))

account_sid = env("TWILIO_ACCOUNT_SID")
auth_token = env("TWILIO_AUTH_TOKEN")

client = Client(account_sid, auth_token)

message = client.messages.create(
    to="+9779845663478",
    from_="+9779813495665",
    body="Hello There. This is a test message.",
)

print(message.sid)
