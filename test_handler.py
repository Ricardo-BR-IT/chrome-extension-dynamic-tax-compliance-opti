import pytest
from handler import execute_action, handle_webhook

def test_calculate_tax_liability_default_payload():
    payload = {
        "transaction_amount": 1500,
        "transaction_currency": "BRL",
        "business_location": "São Paulo",
        "tax_category": "e-commerce",
        "is_exempt": False
    }
    tenant_ctx = {"tenant_id": "t1"}
    result = execute_action("calculate_tax_liability", payload, tenant_ctx)
    assert isinstance(result, dict)
    assert result["status"] == "success"
    # 20% of 1500 = 300.0
    assert result["tax_liability"] == 300.0
    assert result["currency"] == "BRL"

def test_secondary_actions_edge_cases():
    # Edge case: fetch_tax_rates with unknown location/category
    payload_rates = {
        "business_location": "Unknown City",
        "tax_category": "import",
        "transaction_currency": "USD"
    }
    tenant_ctx = {}
    result_rates = execute_action("fetch_tax_rates", payload_rates, tenant_ctx)
    assert result_rates["status"] == "success"
    assert result_rates["tax_rate"] == 0.2
    assert result_rates["currency"] == "USD"

    # Edge case: generate_tax_compliance_report with B2B payload
    payload_report = {
        "company_id": "12345678000199",
        "transactions": [
            {"amount": 10000, "currency": "BRL", "date": "2023-12-31"},
            {"amount": 0, "currency": "BRL", "date": "2024-01-01"},
        ],
        "business_location": "Curitiba",
        "tax_category": "b2b"
    }
    result_report = execute_action("generate_tax_compliance_report", payload_report, tenant_ctx)
    assert result_report["status"] == "success"
    assert "report" in result_report
    report = result_report["report"]
    assert report["status"] == "generated"
    assert isinstance(report["timestamp"], str)
    assert report["payload"] == payload_report

def test_handle_webhook_chrome_extension_event():
    # Simulate a webhook event from a chrome extension for a paid order
    event_type = "orders/paid"
    payload = {
        "transaction_amount": 2500,
        "transaction_currency": "BRL",
        "business_location": "Rio de Janeiro",
        "tax_category": "chrome_extension",
        "is_exempt": False,
        "extension_id": "abcd1234"
    }
    tenant_ctx = {"tenant_id": "chrome-tenant"}
    result = handle_webhook(event_type, payload, tenant_ctx)
    assert isinstance(result, dict)
    assert result["handled"] is True
    assert result["event_type"] == event_type
    assert result["status"] == "success"
    # 20% of 2500 = 500.0
    assert result["tax_liability"] == 500.0
    assert result["currency"] == "BRL"

def test_boundary_and_invalid_values():
    tenant_ctx = {}

    # Zero transaction amount
    payload_zero = {
        "transaction_amount": 0,
        "transaction_currency": "BRL",
        "business_location": "Recife",
        "tax_category": "services",
        "is_exempt": False
    }
    result_zero = execute_action("calculate_tax_liability", payload_zero, tenant_ctx)
    assert result_zero["status"] == "success"
    assert result_zero["tax_liability"] == 0.0

    # Negative transaction amount should raise ValueError
    payload_negative = {
        "transaction_amount": -100,
        "transaction_currency": "BRL",
        "business_location": "Recife",
        "tax_category": "services",
        "is_exempt": False
    }
    with pytest.raises(ValueError):
        execute_action("calculate_tax_liability", payload_negative, tenant_ctx)

    # is_exempt True should always return zero tax
    payload_exempt = {
        "transaction_amount": 1000,
        "transaction_currency": "BRL",
        "business_location": "Brasilia",
        "tax_category": "education",
        "is_exempt": True
    }
    result_exempt = execute_action("calculate_tax_liability", payload_exempt, tenant_ctx)
    assert result_exempt["status"] == "success"
    assert result_exempt["tax_liability"] == 0.0

    # Unknown action should return error
    payload = {"foo": "bar"}
    result_unknown = execute_action("unknown_action", payload, tenant_ctx)
    assert result_unknown["status"] == "error"
    assert "Unknown action" in result_unknown["message"]

    # Non-dict payload should raise ValueError
    with pytest.raises(ValueError):
        execute_action("calculate_tax_liability", "not_a_dict", tenant_ctx)

    # handle_webhook with unhandled event_type
    result_unhandled = handle_webhook("random_event", {}, {})
    assert result_unhandled["handled"] is False
    assert result_unhandled["event_type"] == "random_event"