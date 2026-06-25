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

from unittest.mock import MagicMock
import google.auth
google.auth.default = MagicMock(return_value=(None, "mock-project-id"))

import pytest
from app.agent import redeem_discount, DISCOUNT_CODES, REGISTERED_USERS


@pytest.fixture(autouse=True)
def reset_discount_codes():
    """Fixture to reset in-memory DISCOUNT_CODES database to original state before each test."""
    original_codes = {
        "WELCOME50": {"discount": "50% off", "redeemed": False, "redeemed_by": None},
        "SUMMER20": {"discount": "20% off", "redeemed": False, "redeemed_by": None},
    }
    DISCOUNT_CODES.clear()
    for k, v in original_codes.items():
        DISCOUNT_CODES[k] = v.copy()


def test_redeem_discount_success() -> None:
    """Verifies that a valid user can redeem a valid code and correctly updates the state."""
    user = "user123"
    code = "WELCOME50"

    result = redeem_discount(user, code)

    assert "Success" in result
    assert "successfully redeemed" in result
    assert DISCOUNT_CODES[code]["redeemed"] is True
    assert DISCOUNT_CODES[code]["redeemed_by"] == user.lower()


def test_redeem_discount_empty_user_id() -> None:
    """Verifies that empty user_id strings or whitespace are rejected."""
    assert "Error" in redeem_discount("", "WELCOME50")
    assert "Error" in redeem_discount("   ", "WELCOME50")


def test_redeem_discount_unregistered_user() -> None:
    """Verifies that unregistered users are blocked from redeeming codes."""
    result = redeem_discount("malicious_attacker", "WELCOME50")
    assert "Error" in result
    assert "not a registered user" in result
    assert DISCOUNT_CODES["WELCOME50"]["redeemed"] is False


def test_redeem_discount_invalid_code() -> None:
    """Verifies that invalid codes are rejected."""
    result = redeem_discount("user123", "INVALID_CODE_999")
    assert "Error" in result
    assert "invalid" in result


def test_redeem_discount_already_redeemed() -> None:
    """Verifies double-spending is blocked (cannot redeem an already redeemed code)."""
    # First redemption
    redeem_discount("user123", "WELCOME50")

    # Second redemption attempt (same user)
    result_same = redeem_discount("user123", "WELCOME50")
    assert "Error" in result_same
    assert "already been redeemed" in result_same

    # Second redemption attempt (different user)
    result_diff = redeem_discount("customer99", "WELCOME50")
    assert "Error" in result_diff
    assert "already been redeemed" in result_diff


def test_redeem_discount_case_insensitivity() -> None:
    """Verifies that user ID and discount code inputs are handled case-insensitively."""
    # Inputs with mixed cases
    user = "uSeR123"
    code = "welCoMe50"

    result = redeem_discount(user, code)

    assert "Success" in result
    assert DISCOUNT_CODES["WELCOME50"]["redeemed"] is True
    assert DISCOUNT_CODES["WELCOME50"]["redeemed_by"] == "user123"
