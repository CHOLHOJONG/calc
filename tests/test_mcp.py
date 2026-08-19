import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.mcp_server import MCPHandler
from app.mock_db import mock_db

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_database():
    mock_db.reset()


def test_mcp_list_tools():
    # Via direct handler
    tools = MCPHandler.list_tools()
    tool_names = [t["name"] for t in tools]
    assert "perform_calculation" in tool_names
    assert "get_calculation_history" in tool_names
    assert "delete_calculation_history" in tool_names
    assert "clear_all_calculation_history" in tool_names

    # Via API endpoint
    res = client.get("/api/v1/mcp/tools")
    assert res.status_code == 200
    assert len(res.json()["tools"]) == 4


def test_mcp_perform_calculation_tool():
    # Direct handler call
    res = MCPHandler.call_tool("perform_calculation", {
        "operand1": 8,
        "operator": "*",
        "operand2": 7,
        "creator_id": "mcp_child"
    })
    assert res["isError"] is False
    assert "8 × 7 = 56" in res["content"][0]["text"]

    # Via API endpoint
    res_api = client.post("/api/v1/mcp/call", json={
        "name": "perform_calculation",
        "arguments": {
            "operand1": 15,
            "operator": "-",
            "operand2": 5,
            "creator_id": "mcp_child"
        }
    })
    assert res_api.status_code == 200
    data = res_api.json()
    assert data["isError"] is False
    assert "15 - 5 = 10" in data["content"][0]["text"]


def test_mcp_get_history_tool():
    # Perform calculation first
    MCPHandler.call_tool("perform_calculation", {
        "operand1": 3,
        "operator": "+",
        "operand2": 3,
        "creator_id": "mcp_user_1"
    })

    res = MCPHandler.call_tool("get_calculation_history", {
        "creator_id": "mcp_user_1",
        "requester_role": "CHILD"
    })
    assert res["isError"] is False
    assert "3 + 3 = 6" in res["content"][0]["text"]


def test_mcp_parental_deletion_guard():
    # Create item
    calc_res = MCPHandler.call_tool("perform_calculation", {
        "operand1": 9,
        "operator": "/",
        "operand2": 3,
        "creator_id": "mcp_user_1"
    })
    text = calc_res["content"][0]["text"]
    # Extract ID from "Saved with ID calc_xxxx"
    hist_id = text.split("Saved with ID ")[1].rstrip(")")

    # 1. Unauthorized child role
    del_child = MCPHandler.call_tool("delete_calculation_history", {
        "history_id": hist_id,
        "requester_role": "CHILD",
        "parent_pin": "1234"
    })
    assert del_child["isError"] is True
    assert "Only parents can delete" in del_child["content"][0]["text"]

    # 2. Parent with wrong PIN
    del_bad_pin = MCPHandler.call_tool("delete_calculation_history", {
        "history_id": hist_id,
        "requester_role": "PARENT",
        "parent_pin": "0000"
    })
    assert del_bad_pin["isError"] is True
    assert "Invalid Parent PIN" in del_bad_pin["content"][0]["text"]

    # 3. Parent with correct PIN
    del_ok = MCPHandler.call_tool("delete_calculation_history", {
        "history_id": hist_id,
        "requester_role": "PARENT",
        "parent_pin": "1234"
    })
    assert del_ok["isError"] is False
    assert "Successfully deleted" in del_ok["content"][0]["text"]
