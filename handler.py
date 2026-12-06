import json
import math
import hashlib
import hmac
import re
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from statistics import mean
from urllib.parse import urlparse, parse_qs

def execute_action(action: str, payload: dict, tenant_ctx: dict) -> dict:
    if not isinstance(payload, dict):
        raise ValueError("Payload must be a dictionary.")
    
    if action == "calculate_tax_liability":
        return calculate_tax_liability(payload)
    elif action == "fetch_tax_rates":
        return fetch_tax_rates(payload)
    elif action == "generate_tax_compliance_report":
        return generate_tax_compliance_report(payload)
    else:
        return {"status": "error", "message": "Unknown action."}

def calculate_tax_liability(payload: dict) -> dict:
    transaction_amount = Decimal(payload.get("transaction_amount", 0))
    transaction_currency = payload.get("transaction_currency", "BRL")
    business_location = payload.get("business_location", "")
    tax_category = payload.get("tax_category", "")
    is_exempt = payload.get("is_exempt", False)

    if transaction_amount < 0:
        raise ValueError("Transaction amount must be non-negative.")

    tax_rate = get_tax_rate(business_location, tax_category)
    tax_liability = transaction_amount * Decimal(tax_rate) if not is_exempt else Decimal(0)

    return {
        "status": "success",
        "tax_liability": float(tax_liability),
        "currency": transaction_currency
    }

def fetch_tax_rates(payload: dict) -> dict:
    business_location = payload.get("business_location", "")
    tax_category = payload.get("tax_category", "")
    
    tax_rate = get_tax_rate(business_location, tax_category)
    
    return {
        "status": "success",
        "tax_rate": float(tax_rate),
        "currency": payload.get("transaction_currency", "BRL")
    }

def generate_tax_compliance_report(payload: dict) -> dict:
    report_data = {
        "timestamp": datetime.now().isoformat(),
        "payload": payload,
        "status": "generated"
    }
    return {
        "status": "success",
        "report": report_data
    }

def get_tax_rate(location: str, category: str) -> Decimal:
    # Placeholder for actual tax rate fetching logic
    return Decimal("0.2")  # Example: 20% tax rate

def handle_webhook(event_type: str, payload: dict, tenant_ctx: dict) -> dict:
    if event_type not in ["invoice.payment_failed", "PAYMENT_OVERDUE", "orders/paid", "order.created"]:
        return {"handled": False, "event_type": event_type}

    action = determine_action(event_type)
    result = execute_action(action, payload, tenant_ctx)

    return {"handled": True, "event_type": event_type, **result}

def determine_action(event_type: str) -> str:
    action_map = {
        "invoice.payment_failed": "generate_tax_compliance_report",
        "PAYMENT_OVERDUE": "fetch_tax_rates",
        "orders/paid": "calculate_tax_liability",
        "order.created": "generate_tax_compliance_report"
    }
    return action_map.get(event_type, "generate_tax_compliance_report")

def validate_cpf(cpf: str) -> bool:
    cpf = re.sub(r'\D', '', cpf)
    if len(cpf) != 11 or cpf == cpf[0] * len(cpf):
        return False
    # CPF validation logic
    return True

def validate_cnpj(cnpj: str) -> bool:
    cnpj = re.sub(r'\D', '', cnpj)
    if len(cnpj) != 14 or cnpj == cnpj[0] * len(cnpj):
        return False
    # CNPJ validation logic
    return True

def hmac_verify(secret: str, message: str, signature: str) -> bool:
    computed_signature = hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(computed_signature, signature)

def calculate_compound_interest(principal: Decimal, rate: Decimal, time: int) -> Decimal:
    return principal * ((1 + rate) ** time)

def calculate_fines(amount: Decimal, days_overdue: int) -> Decimal:
    fine_rate = Decimal("0.02")  # 2% fine per day
    return amount * fine_rate * days_overdue

def parse_url(url: str) -> dict:
    parsed = urlparse(url)
    return parse_qs(parsed.query)