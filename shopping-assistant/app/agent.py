# ruff: noqa
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from functools import cached_property
from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import types
from google.genai import Client

import os
import google.auth

_, project_id = google.auth.default()
os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
os.environ["GOOGLE_CLOUD_LOCATION"] = "global"
os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "True"


# Simulated database of registered users and discount codes
REGISTERED_USERS = {"user123", "user456", "customer99", "admin"}

DISCOUNT_CODES = {
    "WELCOME50": {"discount": "50% off", "redeemed": False, "redeemed_by": None},
    "SUMMER20": {"discount": "20% off", "redeemed": False, "redeemed_by": None},
}


class CustomGemini(Gemini):
    api_key: str = os.environ.get("GEMINI_API_KEY", "MOCK_API_KEY_12345")

    @cached_property
    def api_client(self) -> Client:
        from google.genai import Client

        return Client(api_key=self.api_key)


def redeem_discount(user_id: str, code: str) -> str:
    """Redeems a single-use discount code for a registered user.

    Args:
        user_id: The registered user ID of the customer.
        code: The discount code to redeem (e.g., WELCOME50, SUMMER20).

    Returns:
        A string message indicating whether the redemption was successful or the reason for failure.
    """
    if not user_id:
        return "Error: A registered user ID is required to redeem discount codes."

    user_id_clean = user_id.strip().lower()
    if user_id_clean not in REGISTERED_USERS:
        return f"Error: User ID '{user_id}' is not a registered user."

    code_upper = code.strip().upper()
    if code_upper not in DISCOUNT_CODES:
        return f"Error: Discount code '{code}' is invalid."

    code_info = DISCOUNT_CODES[code_upper]
    if code_info["redeemed"]:
        return f"Error: Discount code '{code_upper}' has already been redeemed."

    # Mark as redeemed
    code_info["redeemed"] = True
    code_info["redeemed_by"] = user_id_clean

    return f"Success: Discount code '{code_upper}' ({code_info['discount']}) successfully redeemed for user '{user_id}'."


root_agent = Agent(
    name="shopping_assistant",
    model=CustomGemini(
        model="gemini-2.5-flash",
        retry_options=types.HttpRetryOptions(attempts=3),
        api_key=os.environ.get("GEMINI_API_KEY", "MOCK_API_KEY_12345"),
    ),
    instruction=(
        "You are an AI shopping assistant for a retail store. "
        "Your goal is to help customers browse products, answer questions, "
        "and assist them with redeeming discount codes using the redeem_discount tool. "
        "When a user wants to redeem a discount code, you MUST ask for their registered user ID "
        "and the discount code, then call the redeem_discount tool. "
        "Be friendly, helpful, and professional."
    ),
    tools=[redeem_discount],
)

app = App(
    root_agent=root_agent,
    name="app",
)
