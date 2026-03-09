import os
import datetime
import json
import google.generativeai as genai
from pydantic import BaseModel, Field
from typing import List, Optional
from dotenv import load_dotenv

# Load environment variables (for GOOGLE_API_KEY)
load_dotenv()

# 1. Provide the JSON Schema for the IntentMandate tool
# This schema aligns with ap2.types.mandate.IntentMandate
def create_intent_mandate(
    natural_language_description: str,
    merchants: Optional[List[str]] = None,
    skus: Optional[List[str]] = None,
    requires_refundability: bool = False,
    user_cart_confirmation_required: bool = True,
    days_until_expiry: int = 7
) -> dict:
    """
    Creates a structured Intent Mandate for the Agent Payments Protocol (AP2).

    Args:
        natural_language_description: Clear description of what the user wants to buy.
        merchants: (Optional) List of preferred merchants.
        skus: (Optional) List of specific product IDs or SKUs.
        requires_refundability: Whether the items must be refundable.
        user_cart_confirmation_required: Whether the user must approve the cart before payment.
        days_until_expiry: How many days until this intent expires (default 7).
    """
    expiry_date = (datetime.datetime.now() + datetime.timedelta(days=days_until_expiry)).isoformat()
    return {
        "natural_language_description": natural_language_description,
        "merchants": merchants,
        "skus": skus,
        "requires_refundability": requires_refundability,
        "user_cart_confirmation_required": user_cart_confirmation_required,
        "intent_expiry": expiry_date
    }

# 2. Configure Gemini
api_key = os.getenv("GOOGLE_API_KEY")
if not api_key:
    print("Warning: GOOGLE_API_KEY not found in environment. Please set it in a .env file.")
else:
    genai.configure(api_key=api_key)

# 3. Define the Model with Tools
model = genai.GenerativeModel(
    model_name='gemini-1.5-flash',
    tools=[create_intent_mandate],
    system_instruction=(
        "You are a sophisticated Shopping Assistant for the Agent Payments Protocol (AP2). "
        "Your job is to listen to the user's shopping request and extract the parameters "
        "needed to create an Intent Mandate. "
        "Be specific in the natural_language_description. "
        "If the user mentions specific brands or products, include them in the description or SKUs. "
        "Always call the 'create_intent_mandate' tool once you have understood the request."
    )
)

def run_ai_brain(user_query: str):
    print(f"\nUser Query: {user_query}")
    print("-" * 30)

    chat = model.start_chat()
    response = chat.send_message(user_query)

    # Check if a tool was called
    if response.candidates[0].content.parts[0].function_call:
        fc = response.candidates[0].content.parts[0].function_call
        # Convert the Map to a clean dict
        intent_data = dict(fc.args)
        print("AI successfully generated an Intent Mandate:")
        print(json.dumps(intent_data, indent=2))
        return intent_data
    else:
        print("AI Response (No tool call):")
        print(response.text)
        return None

if __name__ == "__main__":
    if api_key:
        # Example Test Queries
        run_ai_brain("I want to buy a pair of blue running shoes for under $100. Must be refundable.")
        run_ai_brain("Get me a large pepperoni pizza from Dominoes.")
    else:
        print("Please provide a GOOGLE_API_KEY to run the AI Brain.")
