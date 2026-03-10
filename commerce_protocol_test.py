import json
import unittest
from ap2.crypto_utils import generate_key_pair, get_private_key_pem, get_public_key_pem, sign_cart_mandate, sign_payment_mandate, hash_object
from commerce_processor_gateway import CommerceProcessorGateway
from ap2.types.mandate import PaymentMandate, PaymentMandateContents
from ap2.types.payment_request import PaymentItem, PaymentCurrencyAmount, PaymentResponse

class TestAP2CommerceProtocol(unittest.TestCase):
    def setUp(self):
        self.gateway = CommerceProcessorGateway()
        self.user_priv, self.user_pub = generate_key_pair()
        self.user_priv_pem = get_private_key_pem(self.user_priv)
        self.user_pub_pem = get_public_key_pem(self.user_pub)
        
        # Onboard the user agent at the processor
        self.gateway.onboard_user_device("USER_AGENT_001", self.user_pub_pem)

    def test_valid_commerce_settlement(self):
        """Test a valid commerce mandate chain."""
        payment_contents = PaymentMandateContents(
            payment_mandate_id="pm_val_101",
            payment_details_id="txn_val_101",
            payment_details_total=PaymentItem(label="Order", amount=PaymentCurrencyAmount(currency="USD", value=99.99)),
            payment_response=PaymentResponse(request_id="txn_val_101", method_name="CARD", details={"token": "fake"}),
            merchant_agent="Amazon"
        )
        mandate = PaymentMandate(payment_mandate_contents=payment_contents)
        
        # Sign the mandate
        cart_hash = "fake_cart_hash_abc"
        mandate.user_authorization = sign_payment_mandate(
            payment_contents.model_dump(),
            cart_hash,
            self.user_priv_pem
        )
        
        result = self.gateway.process_payment(json.dumps(mandate.model_dump()))
        self.assertTrue(result["success"])
        self.assertIn("AP2-COMM-", result["txn_id"])

    def test_forged_commerce_signature(self):
        """Test that a forged signature is rejected."""
        # Hacker generates their own key
        hacker_priv, _ = generate_key_pair()
        hacker_priv_pem = get_private_key_pem(hacker_priv)
        
        payment_contents = PaymentMandateContents(
            payment_mandate_id="pm_hack",
            payment_details_id="txn_hack",
            payment_details_total=PaymentItem(label="Total", amount=PaymentCurrencyAmount(currency="USD", value=0.01)),
            payment_response=PaymentResponse(request_id="txn_hack", method_name="CARD", details={}),
            merchant_agent="Malicious Store"
        )
        mandate = PaymentMandate(payment_mandate_contents=payment_contents)
        
        # Hacker signs the mandate with THEIR key, but claims it's for USER_AGENT_001
        mandate.user_authorization = sign_payment_mandate(
            payment_contents.model_dump(),
            "cart_hash",
            hacker_priv_pem
        )
        
        result = self.gateway.process_payment(json.dumps(mandate.model_dump()))
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "SECURITY ALERT: Signature forgery detected.")

if __name__ == '__main__':
    unittest.main()
