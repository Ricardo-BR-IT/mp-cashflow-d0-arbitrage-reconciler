import pytest
from handler import execute_action, handle_webhook

@pytest.fixture
def base_payload():
    return {
        "transaction_id": "1234567890",
        "liberation_date_target": "2023-12-01",
        "fee_tier_applied": "D+30",
        "expected_net_amount": 1500.5,
        "actual_payout_amount": 1485.2,
        "is_split_payment": True,
        "currency": "BRL"
    }

def test_calculate_liquidity_cost_variance_invariants(base_payload):
    """Test primary action with standard payload and verify numeric invariants."""
    ctx = {"tenant_id": "tenant_001"}
    result = execute_action("calculate_liquidity_cost_variance", base_payload, ctx)
    
    assert result["action"] == "calculate_liquidity_cost_variance"
    assert result["tenant_id"] == "tenant_001"
    assert isinstance(result["total_arbitrage_cost"], float)
    # Calculation: 1500.5 * (0.0499 - 0.0319) + (1500.5 * 0.0004 * 30)
    # 1500.5 * 0.018 = 27.009; 1500.5 * 0.012 = 18.006; Total = 45.015 -> 45.02
    assert result["total_arbitrage_cost"] == 45.02
    assert result["d0_fee_impact"] == 74.87
    assert result["d30_fee_impact"] == 47.87

def test_reconcile_and_audit_actions(base_payload):
    """Test secondary actions with edge-case values."""
    ctx = {"tenant_id": "corp_99"}
    
    # Test Reconciliation Discrepancy
    recon = execute_action("reconcile_net_settlement_payouts", base_payload, ctx)
    assert recon["status"] == "DISCREPANCY"
    assert recon["variance"] == 15.30
    
    # Test Audit Compliance
    audit = execute_action("audit_fee_structure_compliance", base_payload, ctx)
    assert audit["compliant"] is True
    assert "D+30" in audit["audit_log"]
    
    # Test Invalid Audit Tier
    invalid_payload = {"fee_tier_applied": "D+999"}
    audit_fail = execute_action("audit_fee_structure_compliance", invalid_payload, ctx)
    assert audit_fail["compliant"] is False

def test_handle_webhook_logic():
    """Test webhook classification and fallback triggers."""
    ctx = {"tenant_id": "mp_user_1"}
    
    # Valid event
    res1 = handle_webhook("payment.created", {}, ctx)
    assert res1["handled"] is True
    assert res1["status"] == "processed"
    
    # Fallback event
    res2 = handle_webhook("invoice.payment_failed", {}, ctx)
    assert res2["handled"] is True
    assert res2["action"] == "trigger_pix_fallback"
    
    # Unsupported event
    res3 = handle_webhook("subscription.cancelled", {}, ctx)
    assert res3["handled"] is False
    assert res3["reason"] == "unsupported_event"

def test_boundary_and_invalid_resilience():
    """Test resilience against zero values and unknown actions."""
    ctx = {"tenant_id": "test_env"}
    
    # Zero amount
    zero_payload = {"expected_net_amount": 0}
    res_zero = execute_action("calculate_liquidity_cost_variance", zero_payload, ctx)
    assert res_zero["total_arbitrage_cost"] == 0.0
    
    # Unknown action
    res_unknown = execute_action("invalid_action", {}, ctx)
    assert "error" in res_unknown
    assert res_unknown["error"] == "Unknown action"
    
    # Malformed payload (missing keys)
    res_malformed = execute_action("reconcile_net_settlement_payouts", {}, ctx)
    assert res_malformed["status"] == "MATCHED"
    assert res_malformed["variance"] == 0.00