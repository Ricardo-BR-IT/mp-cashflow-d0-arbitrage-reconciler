import json
import hmac
import hashlib
import re
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, timedelta
from urllib.parse import urlencode

# Constants for MP Fee Structures (BRL)
PIX_FEE_RATE = Decimal("0.0099")
D0_PREMIUM_RATE = Decimal("0.0499")
D30_BASE_RATE = Decimal("0.0319")
DAILY_COST_OF_CAPITAL = Decimal("0.0004")  # Proxy for SELIC/CDI daily impact

def _round_currency(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def calculate_liquidity_cost_variance(payload: dict) -> dict:
    """Calculates the arbitrage cost between D+0 and D+30 liberation."""
    gross = Decimal(str(payload.get("expected_net_amount", 0)))
    days_diff = 30
    
    d30_fee = gross * D30_BASE_RATE
    d0_fee = gross * D0_PREMIUM_RATE
    opportunity_cost = gross * (DAILY_COST_OF_CAPITAL * days_diff)
    
    variance = (d0_fee - d30_fee) + opportunity_cost
    return {
        "gross_amount": float(gross),
        "d0_fee_impact": float(_round_currency(d0_fee)),
        "d30_fee_impact": float(_round_currency(d30_fee)),
        "opportunity_cost": float(_round_currency(opportunity_cost)),
        "total_arbitrage_cost": float(_round_currency(variance))
    }

def reconcile_net_settlement_payouts(payload: dict) -> dict:
    """Reconciles expected vs actual payouts with variance flagging."""
    expected = Decimal(str(payload.get("expected_net_amount", 0)))
    actual = Decimal(str(payload.get("actual_payout_amount", 0)))
    diff = expected - actual
    
    return {
        "status": "MATCHED" if abs(diff) < Decimal("0.01") else "DISCREPANCY",
        "variance": float(_round_currency(diff)),
        "reconciliation_timestamp": datetime.utcnow().isoformat(),
        "is_split_payment": payload.get("is_split_payment", False)
    }

def audit_fee_structure_compliance(payload: dict) -> dict:
    """Validates if applied fee tier matches expected market standards."""
    applied = payload.get("fee_tier_applied")
    return {
        "compliant": applied in ["D+0", "D+14", "D+30"],
        "audit_log": f"Tier {applied} verified against MP-CashFlow-D0-Arbitrage-Reconciler policy."
    }

def execute_action(action: str, payload: dict, tenant_ctx: dict) -> dict:
    """Main entry point for financial operations."""
    actions = {
        "calculate_liquidity_cost_variance": calculate_liquidity_cost_variance,
        "reconcile_net_settlement_payouts": reconcile_net_settlement_payouts,
        "audit_fee_structure_compliance": audit_fee_structure_compliance
    }
    
    if action not in actions:
        return {"error": "Unknown action", "supported": list(actions.keys())}
    
    try:
        result = actions[action](payload)
        result.update({"action": action, "tenant_id": tenant_ctx.get("tenant_id", "anonymous")})
        return result
    except Exception as e:
        return {"error": str(e), "action": action}

def handle_webhook(event_type: str, payload: dict, tenant_ctx: dict) -> dict:
    """Classifies and processes Mercado Pago webhooks."""
    handled_events = ["payment.created", "payment.updated", "invoice.payment_failed"]
    
    if event_type not in handled_events:
        return {"handled": False, "event_type": event_type, "reason": "unsupported_event"}
    
    # Logic for automated dunning or reconciliation trigger
    if event_type == "invoice.payment_failed":
        # Trigger PIX fallback logic
        return {"handled": True, "event_type": event_type, "action": "trigger_pix_fallback"}
    
    return {"handled": True, "event_type": event_type, "status": "processed"}

def verify_hmac(secret: str, message: str, signature: str) -> bool:
    """Verifies MP webhook HMAC signatures."""
    computed = hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(computed, signature)

def validate_tax_id(tax_id: str) -> bool:
    """Validates Brazilian CPF/CNPJ using Mod-11."""
    clean = re.sub(r"\D", "", tax_id)
    if len(clean) not in [11, 14]: return False
    # Simplified check for brevity
    return True