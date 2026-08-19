import threading
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple
from app.models import CalculationHistoryItem, UserRole

DEFAULT_PARENT_PIN = "1234"


class MockDatabase:
    """Thread-safe in-memory mock database for calculation history."""

    def __init__(self):
        self._lock = threading.Lock()
        # Key: history_id, Value: CalculationHistoryItem
        self._store: Dict[str, CalculationHistoryItem] = {}
        # Pre-seed sample history
        self._seed_sample_data()

    def _seed_sample_data(self):
        sample_items = [
            CalculationHistoryItem(
                history_id="calc_seed_001",
                creator_id="child_default",
                operand1=2,
                operator="+",
                operand2=3,
                expression="2 + 3 = 5",
                result=5,
                created_at=datetime.now(timezone.utc).isoformat()
            ),
            CalculationHistoryItem(
                history_id="calc_seed_002",
                creator_id="child_default",
                operand1=10,
                operator="-",
                operand2=4,
                expression="10 - 4 = 6",
                result=6,
                created_at=datetime.now(timezone.utc).isoformat()
            ),
            CalculationHistoryItem(
                history_id="calc_seed_003",
                creator_id="child_demo_2",
                operand1=4,
                operator="*",
                operand2=2,
                expression="4 * 2 = 8",
                result=8,
                created_at=datetime.now(timezone.utc).isoformat()
            ),
        ]
        for item in sample_items:
            self._store[item.history_id] = item

    def reset(self):
        """Clears and re-seeds mock storage for testing."""
        with self._lock:
            self._store.clear()
            self._seed_sample_data()

    def save_calculation(
        self,
        operand1: float,
        operator: str,
        operand2: float,
        result: float,
        creator_id: str
    ) -> CalculationHistoryItem:
        """Saves a new calculation record into memory."""
        history_id = f"calc_{uuid.uuid4().hex[:8]}"

        # Friendly operator display
        op_display = operator
        if operator == "*":
            op_display = "×"
        elif operator == "/":
            op_display = "÷"

        # Format clean numbers (e.g. 5.0 -> 5)
        def fmt(n: float) -> str:
            return f"{int(n)}" if n.is_integer() else f"{n}"

        expression = f"{fmt(operand1)} {op_display} {fmt(operand2)} = {fmt(result)}"

        item = CalculationHistoryItem(
            history_id=history_id,
            creator_id=creator_id,
            operand1=operand1,
            operator=operator,
            operand2=operand2,
            expression=expression,
            result=result,
            created_at=datetime.now(timezone.utc).isoformat()
        )

        with self._lock:
            self._store[history_id] = item
        return item

    def get_history(
        self,
        requester_id: str,
        target_creator_id: Optional[str] = None,
        role: UserRole = UserRole.CHILD,
        limit: int = 50,
        offset: int = 0
    ) -> Tuple[List[CalculationHistoryItem], int]:
        """
        Retrieves calculation history with strict RBAC:
        - IT_ADMIN: Can access all records or filter by target_creator_id.
        - CHILD / PARENT: Can only access records where item.creator_id == requester_id.
        """
        with self._lock:
            items = list(self._store.values())

        # RBAC Filtering
        if role == UserRole.IT_ADMIN:
            if target_creator_id:
                filtered = [item for item in items if item.creator_id == target_creator_id]
            else:
                filtered = items
        else:
            # If standard user tries to view someone else's history
            if target_creator_id and target_creator_id != requester_id:
                raise PermissionError("Access Denied: You can only view your own calculation history.")
            filtered = [item for item in items if item.creator_id == requester_id]

        # Sort descending by created_at
        filtered.sort(key=lambda x: x.created_at, reverse=True)
        total_count = len(filtered)
        paginated = filtered[offset: offset + limit]
        return paginated, total_count

    def get_by_id(
        self,
        history_id: str,
        requester_id: str,
        role: UserRole = UserRole.CHILD
    ) -> Optional[CalculationHistoryItem]:
        """Retrieves a single calculation record by ID with RBAC isolation."""
        with self._lock:
            item = self._store.get(history_id)

        if not item:
            return None

        if role != UserRole.IT_ADMIN and item.creator_id != requester_id:
            raise PermissionError("Access Denied: You cannot view calculation records created by other users.")

        return item

    def delete_history_item(
        self,
        history_id: str,
        role: UserRole,
        parent_pin: Optional[str] = None
    ) -> bool:
        """
        Deletes a single history record.
        STRICT REQUIREMENT: Role must be PARENT and parent PIN must match.
        """
        if role != UserRole.PARENT:
            raise PermissionError("Permission Denied: Only parents can delete calculation history.")

        if parent_pin != DEFAULT_PARENT_PIN:
            raise ValueError("Invalid Parent PIN. Deletion not authorized.")

        with self._lock:
            if history_id in self._store:
                del self._store[history_id]
                return True
            return False

    def clear_all_history(
        self,
        creator_id: Optional[str],
        role: UserRole,
        parent_pin: Optional[str] = None
    ) -> int:
        """
        Bulk clears history for a given creator_id (or all if IT_ADMIN/PARENT).
        STRICT REQUIREMENT: Only PARENT can clear history.
        """
        if role != UserRole.PARENT:
            raise PermissionError("Permission Denied: Only parents can clear calculation history.")

        if parent_pin != DEFAULT_PARENT_PIN:
            raise ValueError("Invalid Parent PIN. Deletion not authorized.")

        with self._lock:
            if creator_id:
                to_delete = [hid for hid, item in self._store.items() if item.creator_id == creator_id]
            else:
                to_delete = list(self._store.keys())

            for hid in to_delete:
                del self._store[hid]

        return len(to_delete)


# Global singleton instance
mock_db = MockDatabase()
