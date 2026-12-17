import paylib as pl
from paylib.webhooks import verify

client = pl.Client(api_key="sk_test_123", retries=3)
charge = client.charges.create(amount=1999, currency="usd", cust="cus_42", idempotencyKey="order-881")
client.charges.capture_all()
client.refunds.create_partial(charge="ch_1", amount=500)
client.payment_intents.confirm(intent_id="pi_9", payment_method="pm_card")
event = verify(payload=b"{}", signature="t=1,v1=abc", secret="whsec_x")
