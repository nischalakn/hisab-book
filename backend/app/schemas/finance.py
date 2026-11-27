"""Schemas for categories, expenses, budgets, alerts, reports, and savings."""

from datetime import date
from decimal import Decimal
from typing import Literal
import uuid
from pydantic import BaseModel, ConfigDict, Field, field_validator


class CategoryCreate(BaseModel):
    """Create a user-owned expense category."""

    name: str = Field(min_length=1, max_length=80)
    icon: str = Field(default="category", min_length=1, max_length=50)
    color: str = Field(default="#64748b", min_length=4, max_length=20)


class CategoryUpdate(BaseModel):
    """Update a user-owned expense category."""

    name: str | None = Field(default=None, min_length=1, max_length=80)
    icon: str | None = Field(default=None, min_length=1, max_length=50)
    color: str | None = Field(default=None, min_length=4, max_length=20)


class CategoryOut(BaseModel):
    """Category response item."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID | None
    name: str
    icon: str
    color: str
    is_default: bool = False


class ExpenseCreate(BaseModel):
    """Create a personal expense."""

    category_id: uuid.UUID
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    expense_date: date
    description: str = Field(default="", max_length=500)
    tags: list[str] = Field(default_factory=list, max_length=20)


class ExpenseUpdate(BaseModel):
    """Update an existing personal expense."""

    category_id: uuid.UUID | None = None
    amount: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    expense_date: date | None = None
    description: str | None = Field(default=None, max_length=500)
    tags: list[str] | None = Field(default=None, max_length=20)


class ExpenseOut(BaseModel):
    """Expense response item."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    category_id: uuid.UUID
    category_name: str = ""
    category_color: str = "#64748b"
    amount: Decimal
    expense_date: date
    description: str
    tags: list[str] = []


class ExpensePageOut(BaseModel):
    """Paginated list of expenses."""

    items: list[ExpenseOut]
    total: int
    page: int
    page_size: int


class IncomeCreate(BaseModel):
    """Create a personal income entry."""

    source: str = Field(min_length=1, max_length=80)
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    income_date: date
    description: str = Field(default="", max_length=500)
    tags: list[str] = Field(default_factory=list, max_length=20)


class IncomeUpdate(BaseModel):
    """Update an existing income entry."""

    source: str | None = Field(default=None, min_length=1, max_length=80)
    amount: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    income_date: date | None = None
    description: str | None = Field(default=None, max_length=500)
    tags: list[str] | None = Field(default=None, max_length=20)


class IncomeOut(BaseModel):
    """Income response item."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    source: str
    amount: Decimal
    income_date: date
    description: str
    tags: list[str] = []


class IncomePageOut(BaseModel):
    """Paginated list of income entries."""

    items: list[IncomeOut]
    total: int
    page: int
    page_size: int


class BudgetCreate(BaseModel):
    """Create or upsert a monthly category budget."""

    category_id: uuid.UUID
    month: str = Field(pattern=r"^\d{4}-\d{2}$", description="YYYY-MM format")
    limit_amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)

    @field_validator("month")
    @classmethod
    def validate_month_range(cls, value: str) -> str:
        """Ensure month portion is between 01 and 12."""
        _, m = value.split("-")
        if not 1 <= int(m) <= 12:
            raise ValueError("Month must be between 01 and 12")
        return value


class BudgetUpdate(BaseModel):
    """Update a budget's monthly limit."""

    limit_amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class BudgetOut(BaseModel):
    """Budget response item."""

    id: uuid.UUID
    user_id: uuid.UUID
    category_id: uuid.UUID
    category_name: str = ""
    category_color: str = "#64748b"
    month: date
    limit_amount: Decimal


class BudgetCopyResponse(BaseModel):
    """Result of copying budgets from one month to another."""

    copied_count: int
    skipped_count: int
    from_month: str
    to_month: str


class AlertRuleCreate(BaseModel):
    """Create a custom budget threshold alert rule."""

    category_id: uuid.UUID | None = None
    threshold_percent: int = Field(ge=1, le=200)
    is_active: bool = True


class AlertRuleUpdate(BaseModel):
    """Update an existing alert rule."""

    category_id: uuid.UUID | None = None
    threshold_percent: int | None = Field(default=None, ge=1, le=200)
    is_active: bool | None = None


class AlertRuleOut(BaseModel):
    """Alert rule response item."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    category_id: uuid.UUID | None
    category_name: str | None = None
    threshold_percent: int
    is_active: bool


class MonthlyTotalItem(BaseModel):
    """Monthly total spend summary point."""

    month: str
    total_spent: Decimal


class WalletSummaryOut(BaseModel):
    """Wallet balance, cashflow, savings rate, and budget pool summary."""

    total_income: Decimal
    total_expenses: Decimal
    wallet_balance: Decimal
    monthly_income: Decimal
    monthly_expenses: Decimal
    monthly_net: Decimal
    savings_rate_percent: float
    max_budget_pool: Decimal
    allocated_budget: Decimal


class MonthlyCashflowItem(BaseModel):
    """Monthly income vs expense vs net savings point."""

    month: str
    income: Decimal
    expense: Decimal
    net: Decimal
    savings_rate_percent: float


class CategoryBreakdownItem(BaseModel):
    """Spending breakdown by category."""

    category_name: str
    color: str
    total: Decimal
    percent: float


class TagBreakdownItem(BaseModel):
    """Spending breakdown by tag."""

    tag: str
    total: Decimal
    count: int


class ComprehensiveReportOut(BaseModel):
    """Comprehensive financial report covering cashflow, savings rate, runway, categories, and tags."""

    year: int
    month: str
    wallet: WalletSummaryOut
    monthly_cashflow: list[MonthlyCashflowItem]
    budget_vs_spend: list["BudgetVsSpendItem"]
    category_breakdown: list[CategoryBreakdownItem]
    tag_breakdown: list[TagBreakdownItem]
    runway_months: float | None = None


class BudgetVsSpendItem(BaseModel):
    """Per-category budget vs actual spending breakdown."""

    category_id: uuid.UUID
    category_name: str
    category_color: str
    budget: Decimal
    spent: Decimal
    remaining: Decimal
    percent_used: float
    status: Literal["ok", "warning", "exceeded"]


class AlertItem(BaseModel):
    """Computed active budget alert for a given month."""

    category_id: uuid.UUID
    category_name: str
    threshold_percent: int
    percent_used: float
    budget: Decimal
    spent: Decimal
    severity: Literal["warning", "exceeded"]
    message: str


class ContributionCreate(BaseModel):
    """Add a contribution toward a savings goal."""

    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    contributed_on: date
    note: str = Field(default="", max_length=255)


class ContributionOut(BaseModel):
    """Savings contribution response item."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    goal_id: uuid.UUID
    amount: Decimal
    contributed_on: date
    note: str


class SavingsGoalCreate(BaseModel):
    """Create a savings goal."""

    name: str = Field(min_length=1, max_length=120)
    target_amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    target_date: date | None = None


class SavingsGoalUpdate(BaseModel):
    """Update a savings goal."""

    name: str | None = Field(default=None, min_length=1, max_length=120)
    target_amount: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    target_date: date | None = None


class SavingsGoalOut(BaseModel):
    """Savings goal response with computed totals and contributions."""

    id: uuid.UUID
    user_id: uuid.UUID
    name: str
    target_amount: Decimal
    target_date: date | None
    total_saved: Decimal
    progress_percent: float
    contributions: list[ContributionOut] = []
