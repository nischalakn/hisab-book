"""ORM model exports for Alembic metadata discovery."""

from app.models.auth import Login, UserProfile
from app.models.base import Base
from app.models.finance import (
    AlertRule,
    Budget,
    Category,
    Expense,
    Income,
    SavingsContribution,
    SavingsGoal,
)
from app.models.group import (
    ExpenseGroup,
    ExpenseSplit,
    GroupMember,
    Settlement,
    SharedExpense,
)

__all__ = [
    "AlertRule",
    "Base",
    "Budget",
    "Category",
    "Expense",
    "ExpenseGroup",
    "ExpenseSplit",
    "GroupMember",
    "Income",
    "Login",
    "SavingsContribution",
    "SavingsGoal",
    "Settlement",
    "SharedExpense",
    "UserProfile",
]
