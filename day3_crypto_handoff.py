import json
from ap2.types.mandate import CartContents, CartMandate, IntentMandate, PaymentMandate, PaymentMandateContents
from ap2.types.payment_request import PaymentRequest, PaymentDetailsInit, PaymentItem, PaymentCurrencyAmount, PaymentMethodData
from ap2.types.payment_request import PaymentResponse
from ap2.crypto_utils import generate_key_pair, get_private_key_pem, get_public_key_pem, sign_cart_mandate, sign_payment_mandate, hash_object
from datetime import datetime, timedelta, timezone

def run_crypto_handoff():
    print("--- Day 3-4: The Cryptographic Handoff ---")

    # 1. Setup Keys
    print("\n[Step 1] Generating Merchant and User RSA Key Pairs...")
    merchant_priv, merchant_pub = generate_key_pair()
    user_priv, user_pub = generate_key_pair()

    merchant_priv_pem = get_private_key_pem(merchant_priv)
    user_priv_pem = get_private_key_pem(user_priv)
    user_pub_pem = get_public_key_pem(user_pub)

    # 2. Mock an Intent Mandate (from Day 2 AI Brain)
    print("\n[Step 2] Mocking Intent Mandate...")
    intent = IntentMandate(
        natural_language_description="A pair of blue running shoes for under $100",
        intent_expiry=(datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
    )
    print(f"Intent Description: {intent.natural_language_description}")

    # 3. Merchant creates and signs a CartMandate
    print("\n[Step 3] Merchant Generating Signed CartMandate...")
    cart_id = "cart_98765"
    payment_request = PaymentRequest(
        method_data=[PaymentMethodData(supported_methods="CARD")],
        details=PaymentDetailsInit(
            id="details_123",
            display_items=[
                PaymentItem(label="Blue Running Shoes", amount=PaymentCurrencyAmount(currency="USD", value=85.00))
            ],
            total=PaymentItem(label="Total", amount=PaymentCurrencyAmount(currency="USD", value=85.00))
        )
    )

    contents = CartContents(
        id=cart_id,
        user_cart_confirmation_required=True,
        payment_request=payment_request,
        cart_expiry=(datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat(),
        merchant_name="Universal Store"
    )

    cart_mandate = CartMandate(contents=contents)
    # Use our new crypto_utils to sign!
    cart_mandate.merchant_authorization = sign_cart_mandate(contents.model_dump(), merchant_priv_pem)

    print(f"Merchant Auth Signature (JWT): {cart_mandate.merchant_authorization[:50]}...")

    # 4. User creates and signs a PaymentMandate
    print("\n[Step 4] User Authorizing Transaction (Signing PaymentMandate)...")

    payment_response = PaymentResponse(
        request_id=payment_request.details.id,
        method_name="CARD",
        details={"token": "tkn_secure_123"}
    )

    payment_contents = PaymentMandateContents(
        payment_mandate_id="pm_555",
        payment_details_id=payment_request.details.id,
        payment_details_total=payment_request.details.total,
        payment_response=payment_response,
        merchant_agent="Universal Store"
    )

    payment_mandate = PaymentMandate(payment_mandate_contents=payment_contents)

    # User signs over the Cart Mandate and the Payment Mandate
    cart_hash = hash_object(cart_mandate.model_dump())
    payment_mandate.user_authorization = sign_payment_mandate(
        payment_contents.model_dump(),
        cart_hash,
        user_priv_pem
    )

    print(f"User Auth Signature (JWT): {payment_mandate.user_authorization[:50]}...")

    # 5. Final Verification with the Processor Gateway
    from commerce_processor_gateway import CommerceProcessorGateway
    processor = CommerceProcessorGateway()
    
    # Onboard the user agent public key
    processor.onboard_user_device("USER_AGENT_001", user_pub_pem)
    
    # Process the mandate
    result = processor.process_payment(json.dumps(payment_mandate.model_dump()))
    
    if result["success"]:
        print("\n[Success] Transaction Settled and Verified by Processor.")
        print(f"Transaction ID: {result['txn_id']}")
    else:
        print(f"\n[Error] Settlement Failed: {result['error']}")

    print("-" * 50)

if __name__ == "__main__":
    run_crypto_handoff()
