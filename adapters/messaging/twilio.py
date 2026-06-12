from twilio.rest import Client

account_sid = "AC132cb4af50f40811d32ae06d4898ed55"
auth_token = "e12ed36f5bb18d2bb5d96cf238297185"

client = Client(account_sid, auth_token)

message = client.messages.create(
    to="+9779845663478",
    from_="+9779813495665",
    body="Hello There. This is a test message.",
)

print(message.sid)
