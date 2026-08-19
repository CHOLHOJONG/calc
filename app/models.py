from datetime import datetime, timezone
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class OperatorType(str, Enum):
    ADD = "+"
    SUBTRACT = "-"
    MULTIPLY = "*"
    DIVIDE = "/"


class UserRole(str, Enum):
    CHILD = "CHILD"
    PARENT = "PARENT"
    IT_ADMIN = "IT_ADMIN"


class CalculationRequest(BaseModel):
    operand1: float = Field(..., description="First operand for calculation")
    operator: OperatorType = Field(..., description="Arithmetic operator (+, -, *, /)")
    operand2: float = Field(..., description="Second operand for calculation")
    creator_id: str = Field(default="child_default", description="Identifier of the user/session creating the calculation")


class CalculationHistoryItem(BaseModel):
    history_id: str = Field(..., description="Unique calculation record identifier")
    creator_id: str = Field(..., description="User ID or session ID who performed the calculation")
    operand1: float = Field(..., description="First operand")
    operator: str = Field(..., description="Operator symbol (+, -, *, /)")
    operand2: float = Field(..., description="Second operand")
    expression: str = Field(..., description="Human readable expression, e.g. '5 + 3 = 8'")
    result: float = Field(..., description="Computed numerical result")
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
        description="ISO 8601 UTC timestamp of creation"
    )


class HistoryQueryResponse(BaseModel):
    total_count: int = Field(..., description="Total number of history items returned")
    items: List[CalculationHistoryItem] = Field(default_factory=list, description="List of calculation history items")


class HistoryDeleteResponse(BaseModel):
    success: bool = Field(..., description="Whether deletion was successful")
    deleted_count: int = Field(..., description="Number of items deleted")
    message: str = Field(..., description="Status message")


class ParentGateVerifyRequest(BaseModel):
    parent_pin: Optional[str] = Field(None, description="4-digit Parental PIN (default: '1234')")
    challenge_id: Optional[str] = Field(None, description="Optional challenge question ID")
    answer: Optional[int] = Field(None, description="Answer to the math challenge")


class ParentGateVerifyResponse(BaseModel):
    verified: bool = Field(..., description="Whether parental verification succeeded")
    token: Optional[str] = Field(None, description="Temporary parental verification token if successful")
    message: str = Field(..., description="Verification result message")


class ErrorResponse(BaseModel):
    error_code: str = Field(..., description="Standardized error code")
    message: str = Field(..., description="Human readable error explanation")
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
        description="Error occurrence timestamp"
    )
