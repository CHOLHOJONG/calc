from typing import Any, Dict, List
from app.mock_db import mock_db
from app.models import UserRole

# Standard MCP Tool Definitions
MCP_TOOLS: List[Dict[str, Any]] = [
    {
        "name": "perform_calculation",
        "description": "Performs basic arithmetic (+, -, *, /) for toddlers and saves the result to the history database.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "operand1": {"type": "number", "description": "First number"},
                "operator": {"type": "string", "enum": ["+", "-", "*", "/"], "description": "Arithmetic operator"},
                "operand2": {"type": "number", "description": "Second number"},
                "creator_id": {"type": "string", "default": "child_default", "description": "Identifier of the creator/session"}
            },
            "required": ["operand1", "operator", "operand2"]
        }
    },
    {
        "name": "get_calculation_history",
        "description": "Retrieves calculation history records. Children only see their own; IT Admins see all.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "creator_id": {"type": "string", "description": "User ID of requester / target creator"},
                "requester_role": {"type": "string", "enum": ["CHILD", "PARENT", "IT_ADMIN"], "default": "CHILD", "description": "Role of the requester"},
                "limit": {"type": "integer", "default": 20, "description": "Max history items to retrieve"}
            },
            "required": ["creator_id"]
        }
    },
    {
        "name": "delete_calculation_history",
        "description": "Deletes a specific calculation history item. RESTRICTED: Requires PARENT role and valid parent PIN.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "history_id": {"type": "string", "description": "The unique ID of the calculation history item"},
                "requester_role": {"type": "string", "enum": ["CHILD", "PARENT", "IT_ADMIN"], "description": "Must be PARENT"},
                "parent_pin": {"type": "string", "description": "4-digit parental security PIN (e.g. 1234)"}
            },
            "required": ["history_id", "requester_role", "parent_pin"]
        }
    },
    {
        "name": "clear_all_calculation_history",
        "description": "Clears all calculation history records for a creator. RESTRICTED: Requires PARENT role and valid parent PIN.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "creator_id": {"type": "string", "description": "Target creator ID to clear"},
                "requester_role": {"type": "string", "enum": ["CHILD", "PARENT", "IT_ADMIN"], "description": "Must be PARENT"},
                "parent_pin": {"type": "string", "description": "4-digit parental security PIN (e.g. 1234)"}
            },
            "required": ["creator_id", "requester_role", "parent_pin"]
        }
    }
]


class MCPHandler:
    """Dispatches Model Context Protocol (MCP) tool execution requests."""

    @staticmethod
    def list_tools() -> List[Dict[str, Any]]:
        return MCP_TOOLS

    @staticmethod
    def call_tool(name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        if name == "perform_calculation":
            op1 = float(arguments.get("operand1", 0))
            op = arguments.get("operator", "+")
            op2 = float(arguments.get("operand2", 0))
            creator_id = arguments.get("creator_id", "child_default")

            if op == "+":
                res = op1 + op2
            elif op == "-":
                res = op1 - op2
            elif op == "*":
                res = op1 * op2
            elif op == "/":
                if op2 == 0:
                    return {"isError": True, "content": [{"type": "text", "text": "Error: Division by zero is not allowed."}]}
                res = op1 / op2
            else:
                return {"isError": True, "content": [{"type": "text", "text": f"Error: Unknown operator {op}."}]}

            item = mock_db.save_calculation(
                operand1=op1,
                operator=op,
                operand2=op2,
                result=res,
                creator_id=creator_id
            )
            return {
                "isError": False,
                "content": [{"type": "text", "text": f"Result: {item.expression} (Saved with ID {item.history_id})"}]
            }

        elif name == "get_calculation_history":
            creator_id = arguments.get("creator_id", "child_default")
            role_str = arguments.get("requester_role", "CHILD")
            limit = int(arguments.get("limit", 20))

            try:
                role = UserRole(role_str.upper())
            except ValueError:
                role = UserRole.CHILD

            try:
                items, total = mock_db.get_history(
                    requester_id=creator_id,
                    target_creator_id=creator_id if role != UserRole.IT_ADMIN else None,
                    role=role,
                    limit=limit
                )
                formatted = "\n".join([f"- [{it.created_at[:19]}] {it.expression} (ID: {it.history_id})" for it in items])
                return {
                    "isError": False,
                    "content": [{"type": "text", "text": f"Found {total} records:\n{formatted or 'No history found.'}"}]
                }
            except PermissionError as pe:
                return {"isError": True, "content": [{"type": "text", "text": f"Forbidden: {str(pe)}"}]}

        elif name == "delete_calculation_history":
            history_id = arguments.get("history_id", "")
            role_str = arguments.get("requester_role", "")
            pin = arguments.get("parent_pin", "")

            try:
                role = UserRole(role_str.upper())
            except ValueError:
                role = UserRole.CHILD

            try:
                success = mock_db.delete_history_item(history_id=history_id, role=role, parent_pin=pin)
                if success:
                    return {"isError": False, "content": [{"type": "text", "text": f"Successfully deleted calculation record {history_id}."}]}
                else:
                    return {"isError": True, "content": [{"type": "text", "text": f"Record {history_id} not found."}]}
            except (PermissionError, ValueError) as err:
                return {"isError": True, "content": [{"type": "text", "text": f"Error: {str(err)}"}]}

        elif name == "clear_all_calculation_history":
            creator_id = arguments.get("creator_id", "")
            role_str = arguments.get("requester_role", "")
            pin = arguments.get("parent_pin", "")

            try:
                role = UserRole(role_str.upper())
            except ValueError:
                role = UserRole.CHILD

            try:
                count = mock_db.clear_all_history(creator_id=creator_id, role=role, parent_pin=pin)
                return {"isError": False, "content": [{"type": "text", "text": f"Successfully cleared {count} calculation records for {creator_id}."}]}
            except (PermissionError, ValueError) as err:
                return {"isError": True, "content": [{"type": "text", "text": f"Error: {str(err)}"}]}

        return {"isError": True, "content": [{"type": "text", "text": f"Tool '{name}' not found."}]}
