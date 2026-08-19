from typing import Optional
from fastapi import APIRouter, Header, HTTPException, Query, status

from app.mock_db import DEFAULT_PARENT_PIN, mock_db
from app.models import (
    CalculationHistoryItem,
    CalculationRequest,
    HistoryDeleteResponse,
    HistoryQueryResponse,
    OperatorType,
    ParentGateVerifyRequest,
    ParentGateVerifyResponse,
    UserRole,
)

router = APIRouter(prefix="/api/v1", tags=["Calculator & History"])


@router.post(
    "/calculate",
    response_model=CalculationHistoryItem,
    status_code=status.HTTP_200_OK,
    summary="Perform arithmetic calculation and save history",
    description="Executes +, -, *, or / operations tailored for kids and logs the result into mock database."
)
async def calculate(request: CalculationRequest):
    op = request.operator
    a = request.operand1
    b = request.operand2

    if op == OperatorType.ADD:
        result = a + b
    elif op == OperatorType.SUBTRACT:
        result = a - b
    elif op == OperatorType.MULTIPLY:
        result = a * b
    elif op == OperatorType.DIVIDE:
        if b == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Division by zero is not allowed. (Cannot divide by 0)"
            )
        result = a / b
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported operator '{op}'."
        )

    # Save to mock database
    saved_item = mock_db.save_calculation(
        operand1=a,
        operator=op.value,
        operand2=b,
        result=result,
        creator_id=request.creator_id
    )
    return saved_item


@router.get(
    "/history",
    response_model=HistoryQueryResponse,
    summary="Query calculation history",
    description="Retrieves calculation history. Standard users can only view their own history; IT Admins can view all."
)
async def get_history(
    creator_id: Optional[str] = Query(None, description="Optional target creator ID filter"),
    limit: int = Query(20, ge=1, le=100, description="Max records to return"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    x_user_id: str = Header(default="child_default", alias="X-User-Id", description="Current requester ID"),
    x_user_role: str = Header(default="CHILD", alias="X-User-Role", description="User role: CHILD, PARENT, or IT_ADMIN")
):
    try:
        role = UserRole(x_user_role.upper())
    except ValueError:
        role = UserRole.CHILD

    try:
        items, total_count = mock_db.get_history(
            requester_id=x_user_id,
            target_creator_id=creator_id,
            role=role,
            limit=limit,
            offset=offset
        )
        return HistoryQueryResponse(total_count=total_count, items=items)
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )


@router.get(
    "/history/{history_id}",
    response_model=CalculationHistoryItem,
    summary="Get single calculation history item",
    description="Fetches a specific calculation record by ID with creator / IT Admin isolation."
)
async def get_history_by_id(
    history_id: str,
    x_user_id: str = Header(default="child_default", alias="X-User-Id"),
    x_user_role: str = Header(default="CHILD", alias="X-User-Role")
):
    try:
        role = UserRole(x_user_role.upper())
    except ValueError:
        role = UserRole.CHILD

    try:
        item = mock_db.get_by_id(history_id=history_id, requester_id=x_user_id, role=role)
        if not item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"History record '{history_id}' not found."
            )
        return item
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )


@router.delete(
    "/history/{history_id}",
    response_model=HistoryDeleteResponse,
    summary="Delete a single calculation history item (Parents Only)",
    description="Deletes a calculation record. Restricted exclusively to parents passing the Parental Gate."
)
async def delete_history_item(
    history_id: str,
    parent_pin: Optional[str] = Query(None, description="Parental PIN for authorization"),
    x_user_role: str = Header(default="CHILD", alias="X-User-Role"),
    x_parent_pin: Optional[str] = Header(None, alias="X-Parent-Pin")
):
    pin = x_parent_pin or parent_pin
    try:
        role = UserRole(x_user_role.upper())
    except ValueError:
        role = UserRole.CHILD

    try:
        deleted = mock_db.delete_history_item(history_id=history_id, role=role, parent_pin=pin)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"History record '{history_id}' not found."
            )
        return HistoryDeleteResponse(
            success=True,
            deleted_count=1,
            message=f"History record '{history_id}' successfully deleted by parent."
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )


@router.delete(
    "/history",
    response_model=HistoryDeleteResponse,
    summary="Clear all calculation history (Parents Only)",
    description="Clears all calculation history for a given creator. Restricted exclusively to parents."
)
async def clear_all_history(
    creator_id: Optional[str] = Query(None, description="Target creator ID to clear history for"),
    parent_pin: Optional[str] = Query(None, description="Parental PIN for authorization"),
    x_user_role: str = Header(default="CHILD", alias="X-User-Role"),
    x_parent_pin: Optional[str] = Header(None, alias="X-Parent-Pin")
):
    pin = x_parent_pin or parent_pin
    try:
        role = UserRole(x_user_role.upper())
    except ValueError:
        role = UserRole.CHILD

    try:
        deleted_count = mock_db.clear_all_history(creator_id=creator_id, role=role, parent_pin=pin)
        return HistoryDeleteResponse(
            success=True,
            deleted_count=deleted_count,
            message=f"Successfully cleared {deleted_count} history records."
        )
    except PermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )


@router.post(
    "/parent/verify",
    response_model=ParentGateVerifyResponse,
    summary="Verify Parental Gate PIN or challenge",
    description="Validates parental authority to unlock delete operations on the calculator history."
)
async def verify_parent_gate(request: ParentGateVerifyRequest):
    if request.parent_pin == DEFAULT_PARENT_PIN:
        return ParentGateVerifyResponse(
            verified=True,
            token="parent_auth_session_valid",
            message="Parental verification successful."
        )
    elif request.answer is not None and request.answer == 56:  # e.g., 7 * 8 challenge
        return ParentGateVerifyResponse(
            verified=True,
            token="parent_auth_session_valid",
            message="Math challenge passed successfully."
        )
    else:
        return ParentGateVerifyResponse(
            verified=False,
            token=None,
            message="Parental verification failed. Incorrect PIN or challenge answer."
        )


@router.get(
    "/health",
    tags=["System"],
    summary="Service Health Check"
)
async def health_check():
    return {
        "status": "healthy",
        "service": "kids-calculator-service",
        "version": "1.0.0",
        "project": "cholho-proj"
    }
