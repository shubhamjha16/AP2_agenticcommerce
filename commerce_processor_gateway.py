import json
import base64
import hashlib
from typing import Dict, Any
import jwt
from ap2.types.mandate import PaymentMandate
from ap2.crypto_utils import hash_object

class CommerceProcessorGateway:
    """
    A rigorous payment processor gateway for the Agent Payments Protocol (AP2).
    Simulates the role of an 'Agentic Payment Switch' like Stripe or PayPal
    but for cryptographically signed agent mandates.
    """
    
    def __init__(self):
        self._processed_transactions = []
        self._merchant_registry = {}
        self._user_identity_registry = {}

    def onboard_merchant(self, merchant_id: str, company_name: str, public_key_pem: str):
        self._merchant_registry[merchant_id] = {
            "name": company_name,
            "pub_key": public_key_pem
        }
        print(f"[Processor] Registered Merchant: {company_name} ({merchant_id})")

    def onboard_user_device(self, user_did: str, public_key_pem: str):
        self._user_identity_registry[user_did] = public_key_pem
        print(f"[Processor] Registered User Agent: {user_did}")

    def process_payment(self, payment_mandate_json: str):
        """
        Main entry point for settling an agentic transaction.
        Verifies:
        1. User Non-repudiation (Did the user sign this?)
        2. Transaction Integrity (Has it been changed?)
        3. Expiry & Context
        """
        print("\n[Processor Gateway] Received Payment Mandate. Initiating Verification...")
        
        try:
            # 1. Schema Validation
            data = json.loads(payment_mandate_json)
            mandate = PaymentMandate(**data)
            contents = mandate.payment_mandate_contents
            
            # 2. Key Resolution
            user_did = "USER_AGENT_001" # In production, resolved from JWT sub/iss
            user_pub_key = self._user_identity_registry.get(user_did)
            
            if not user_pub_key:
                return {"success": False, "error": "User Identity Unverified: Public key not found."}

            # 3. Cryptographic Signature Verification
            auth_jwt = mandate.user_authorization
            decoded = jwt.decode(
                auth_jwt, 
                user_pub_key, 
                algorithms=["RS256"],
                options={"verify_iat": True}
            )
            
            # 4. Integrity Validation (SHA-256 Chain)
            # We match the payload hash against the signed 'transaction_data' in the JWT
            payload_hash = hash_object(contents.model_dump())
            if payload_hash not in decoded.get("transaction_data", []):
                return {"success": False, "error": "Integrity Failure: Payment details tampered after signing."}

            # 5. Settlement (Mocked)
            txn_id = f"AP2-COMM-{hashlib.sha256(auth_jwt.encode()).hexdigest()[:12].upper()}"
            
            print(f"[Processor] ✅ AUTHENTIC: Signature verified for {user_did}.")
            print(f"[Processor] ✅ INTEGRITY: Mandate contents matched signed checksum.")
            print(f"[Processor] 💰 SETTLED: Transaction {txn_id} for {contents.payment_details_total.amount.value} {contents.payment_details_total.amount.currency}")
            
            self._processed_transactions.append({"txn_id": txn_id, "amount": contents.payment_details_total.amount.value})
            return {"success": True, "txn_id": txn_id}

        except jwt.InvalidSignatureError:
            return {"success": False, "error": "SECURITY ALERT: Signature forgery detected."}
        except Exception as e:
            return {"success": False, "error": f"Internal Error: {str(e)}"}
