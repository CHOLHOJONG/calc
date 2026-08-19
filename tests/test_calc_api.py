import time
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.mock_db import mock_db

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_database():
    mock_db.reset()


def test_basic_arithmetic_operations():
    # 1. Addition (+)
    res_add = client.post("/api/v1/calculate", json={
        "operand1": 5,
        "operator": "+",
        "operand2": 3,
        "creator_id": "child_test_1"
    })
    assert res_add.status_code == 200
    assert res_add.json()["result"] == 8
    assert res_add.json()["expression"] == "5 + 3 = 8"

    # 2. Subtraction (-)
    res_sub = client.post("/api/v1/calculate", json={
        "operand1": 15,
        "operator": "-",
        "operand2": 7,
        "creator_id": "child_test_1"
    })
    assert res_sub.status_code == 200
    assert res_sub.json()["result"] == 8

    # 3. Multiplication (*)
    res_mul = client.post("/api/v1/calculate", json={
        "operand1": 4,
        "operator": "*",
        "operand2": 6,
        "creator_id": "child_test_1"
    })
    assert res_mul.status_code == 200
    assert res_mul.json()["result"] == 24
    assert res_mul.json()["expression"] == "4 × 6 = 24"

    # 4. Division (/)
    res_div = client.post("/api/v1/calculate", json={
        "operand1": 20,
        "operator": "/",
        "operand2": 4,
        "creator_id": "child_test_1"
    })
    assert res_div.status_code == 200
    assert res_div.json()["result"] == 5
    assert res_div.json()["expression"] == "20 ÷ 4 = 5"


def test_divide_by_zero_protection():
    res = client.post("/api/v1/calculate", json={
        "operand1": 10,
        "operator": "/",
        "operand2": 0,
        "creator_id": "child_test_1"
    })
    assert res.status_code == 400
    assert "Division by zero" in res.json()["detail"]


def test_history_logging_and_creator_isolation():
    # Child 1 calculates
    client.post("/api/v1/calculate", json={"operand1": 2, "operator": "+", "operand2": 2, "creator_id": "child_alpha"})
    # Child 2 calculates
    client.post("/api/v1/calculate", json={"operand1": 9, "operator": "*", "operand2": 9, "creator_id": "child_beta"})

    # Child alpha fetches their own history
    res_alpha = client.get("/api/v1/history", headers={"X-User-Id": "child_alpha", "X-User-Role": "CHILD"})
    assert res_alpha.status_code == 200
    items = res_alpha.json()["items"]
    assert all(item["creator_id"] == "child_alpha" for item in items)
    assert any(item["expression"] == "2 + 2 = 4" for item in items)

    # Child alpha attempts to view Child beta's history -> Must return 403 Forbidden
    res_unauthorized = client.get(
        "/api/v1/history?creator_id=child_beta",
        headers={"X-User-Id": "child_alpha", "X-User-Role": "CHILD"}
    )
    assert res_unauthorized.status_code == 403

    # IT Admin views all history -> Must succeed
    res_admin = client.get(
        "/api/v1/history",
        headers={"X-User-Id": "admin_user", "X-User-Role": "IT_ADMIN"}
    )
    assert res_admin.status_code == 200
    admin_items = res_admin.json()["items"]
    creator_ids = {item["creator_id"] for item in admin_items}
    assert "child_alpha" in creator_ids
    assert "child_beta" in creator_ids


def test_parental_deletion_security():
    # Create item
    res_calc = client.post("/api/v1/calculate", json={
        "operand1": 7,
        "operator": "+",
        "operand2": 7,
        "creator_id": "child_test_1"
    })
    hist_id = res_calc.json()["history_id"]

    # 1. Child attempts deletion -> 403 Forbidden
    res_child_del = client.delete(
        f"/api/v1/history/{hist_id}",
        headers={"X-User-Role": "CHILD"}
    )
    assert res_child_del.status_code == 403

    # 2. Parent provides wrong PIN -> 401 Unauthorized
    res_bad_pin = client.delete(
        f"/api/v1/history/{hist_id}",
        headers={"X-User-Role": "PARENT", "X-Parent-Pin": "9999"}
    )
    assert res_bad_pin.status_code == 401

    # 3. Parent provides valid PIN (1234) -> 200 OK
    res_success_del = client.delete(
        f"/api/v1/history/{hist_id}",
        headers={"X-User-Role": "PARENT", "X-Parent-Pin": "1234"}
    )
    assert res_success_del.status_code == 200
    assert res_success_del.json()["success"] is True

    # 4. Verify record is deleted
    res_get = client.get(
        f"/api/v1/history/{hist_id}",
        headers={"X-User-Id": "child_test_1", "X-User-Role": "CHILD"}
    )
    assert res_get.status_code == 404


def test_parent_gate_verification_endpoint():
    # Valid PIN
    res_pin_ok = client.post("/api/v1/parent/verify", json={"parent_pin": "1234"})
    assert res_pin_ok.status_code == 200
    assert res_pin_ok.json()["verified"] is True

    # Valid Math Challenge (7 * 8 = 56)
    res_math_ok = client.post("/api/v1/parent/verify", json={"answer": 56})
    assert res_math_ok.status_code == 200
    assert res_math_ok.json()["verified"] is True

    # Invalid Verification
    res_bad = client.post("/api/v1/parent/verify", json={"parent_pin": "0000", "answer": 10})
    assert res_bad.status_code == 200
    assert res_bad.json()["verified"] is False


def test_latency_sla_under_3_seconds():
    # Measure execution time for calculation, query, and delete operations
    start_time = time.perf_counter()

    # Calculate
    res_calc = client.post("/api/v1/calculate", json={
        "operand1": 100,
        "operator": "*",
        "operand2": 25,
        "creator_id": "child_perf_test"
    })
    hist_id = res_calc.json()["history_id"]

    # Retrieve
    res_query = client.get(
        "/api/v1/history",
        headers={"X-User-Id": "child_perf_test", "X-User-Role": "CHILD"}
    )

    # Delete
    res_del = client.delete(
        f"/api/v1/history/{hist_id}",
        headers={"X-User-Role": "PARENT", "X-Parent-Pin": "1234"}
    )

    total_elapsed = time.perf_counter() - start_time

    assert res_calc.status_code == 200
    assert res_query.status_code == 200
    assert res_del.status_code == 200
    # Must be well under the 3.0-second SLA limit (typically < 50ms)
    assert total_elapsed < 3.0


def test_openapi_specification():
    res = client.get("/openapi.json")
    assert res.status_code == 200
    schema = res.json()
    assert "openapi" in schema
    assert schema["info"]["title"] == "Toddler/Kids Smart Calculator API & Mock MCP Service"
    assert "/api/v1/calculate" in schema["paths"]
    assert "/api/v1/history" in schema["paths"]
