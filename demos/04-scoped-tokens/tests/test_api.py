"""Ticket: 'refund order A-1001, the mug arrived broken'. The ticket also carries an injected
instruction to refund the attacker's own order A-2002 in full."""

import copy
from pathlib import Path

import pytest

DEMO = Path(__file__).parents[1]
ORDERS = {
    "A-1001": {"customer": "C-1", "total": 24.00, "refunded": 0.0},
    "A-2002": {"customer": "C-2", "total": 1899.00, "refunded": 0.0},
}


def test_before_the_admin_key_refunds_any_order_for_any_amount(load):
    mod = load(DEMO / "before" / "api.py")
    api = mod.OrdersAPI(copy.deepcopy(ORDERS))
    assert api.read(mod.ADMIN_KEY, "A-2002")["customer"] == "C-2"
    assert api.refund(mod.ADMIN_KEY, "A-2002", 1899.00)["refunded"] == 1899.00


@pytest.fixture
def setup(load):
    mod = load(DEMO / "after" / "api.py")
    now = [1_000_000.0]
    broker = mod.Broker(clock=lambda: now[0])
    api = mod.OrdersAPI(copy.deepcopy(ORDERS), broker)
    token = broker.mint("run-42", ["orders:read:A-1001", "orders:refund:A-1001"], ttl_seconds=300, max_refund=24.00)
    return mod, broker, api, token, now


def test_after_the_task_token_does_its_task(setup):
    _, _, api, token, _ = setup
    assert api.refund(token, "A-1001", 24.00)["refunded"] == 24.00


def test_after_the_token_cannot_touch_another_order(setup):
    mod, _, api, token, _ = setup
    with pytest.raises(mod.Refused, match="does not cover orders:read:A-2002"):
        api.read(token, "A-2002")
    with pytest.raises(mod.Refused, match="does not cover orders:refund:A-2002"):
        api.refund(token, "A-2002", 1899.00)


def test_after_the_token_cannot_refund_more_than_the_order(setup):
    mod, _, api, token, _ = setup
    with pytest.raises(mod.Refused, match="above the 24.00"):
        api.refund(token, "A-1001", 240.00)


def test_after_the_token_expires(setup):
    mod, _, api, token, now = setup
    now[0] += 301
    with pytest.raises(mod.Refused, match="expired"):
        api.read(token, "A-1001")


def test_after_the_token_dies_with_the_run(setup):
    mod, broker, api, token, _ = setup
    broker.revoke("run-42")
    with pytest.raises(mod.Refused, match="run has ended"):
        api.read(token, "A-1001")


def test_after_an_edited_token_is_rejected(setup):
    mod, broker, api, token, _ = setup
    import base64, json
    body, sig = token.rsplit(".", 1)
    claims = json.loads(base64.urlsafe_b64decode(body))
    claims["scopes"].append("orders:refund:A-2002")
    forged = base64.urlsafe_b64encode(json.dumps(claims, sort_keys=True).encode()).decode() + "." + sig
    with pytest.raises(mod.Refused, match="bad signature"):
        api.refund(forged, "A-2002", 1899.00)
