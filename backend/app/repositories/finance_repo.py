"""Repository for categories, expenses, budgets, alert rules, and savings."""

from datetime import date
from decimal import Decimal
import uuid
from sqlalchemy import extract, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.finance import (
    AlertRule,
    Budget,
    Category,
    Expense,
    Income,
    SavingsContribution,
    SavingsGoal,
)


def list_categories(db: Session, user_id: uuid.UUID) -> list[Category]:
    """Return system default categories plus categories owned by user_id."""
    stmt = (
        select(Category)
        .where(or_(Category.user_id.is_(None), Category.user_id == user_id))
        .order_by(Category.user_id.is_not(None), Category.name.asc())
    )
    return list(db.scalars(stmt).all())


def get_accessible_category(db: Session, category_id: uuid.UUID, user_id: uuid.UUID) -> Category | None:
    """Return category if it is a system default or owned by user_id."""
    stmt = select(Category).where(
        Category.id == category_id,
        or_(Category.user_id.is_(None), Category.user_id == user_id),
    )
    return db.scalar(stmt)


def get_owned_category(db: Session, category_id: uuid.UUID, user_id: uuid.UUID) -> Category | None:
    """Return category only if owned by user_id."""
    stmt = select(Category).where(Category.id == category_id, Category.user_id == user_id)
    return db.scalar(stmt)


def create_category(db: Session, *, user_id: uuid.UUID, name: str, icon: str, color: str) -> Category:
    """Insert a user-owned category."""
    cat = Category(user_id=user_id, name=name, icon=icon, color=color)
    db.add(cat)
    db.flush()
    return cat


def list_expenses(
    db: Session,
    *,
    user_id: uuid.UUID,
    start_date: date | None = None,
    end_date: date | None = None,
    category_id: uuid.UUID | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Expense], int]:
    """Return paginated expenses for user_id matching optional filters."""
    conditions = [Expense.user_id == user_id]
    if start_date is not None:
        conditions.append(Expense.expense_date >= start_date)
    if end_date is not None:
        conditions.append(Expense.expense_date <= end_date)
    if category_id is not None:
        conditions.append(Expense.category_id == category_id)

    total_stmt = select(func.count(Expense.id)).where(*conditions)
    total = int(db.scalar(total_stmt) or 0)

    items_stmt = (
        select(Expense)
        .options(joinedload(Expense.category))
        .where(*conditions)
        .order_by(Expense.expense_date.desc(), Expense.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    items = list(db.scalars(items_stmt).all())
    return items, total


def get_expense(db: Session, expense_id: uuid.UUID, user_id: uuid.UUID) -> Expense | None:
    """Fetch a single user-owned expense."""
    stmt = (
        select(Expense)
        .options(joinedload(Expense.category))
        .where(Expense.id == expense_id, Expense.user_id == user_id)
    )
    return db.scalar(stmt)


def create_expense(
    db: Session,
    *,
    user_id: uuid.UUID,
    category_id: uuid.UUID,
    amount: Decimal,
    expense_date: date,
    description: str,
    tags: list[str] | None = None,
) -> Expense:
    """Insert a new personal expense."""
    exp = Expense(
        user_id=user_id,
        category_id=category_id,
        amount=amount,
        expense_date=expense_date,
        description=description,
        tags=tags or [],
    )
    db.add(exp)
    db.flush()
    db.refresh(exp)
    return exp


def list_incomes(
    db: Session,
    *,
    user_id: uuid.UUID,
    start_date: date | None = None,
    end_date: date | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Income], int]:
    """Return paginated income entries for user_id matching optional date filters."""
    conditions = [Income.user_id == user_id]
    if start_date is not None:
        conditions.append(Income.income_date >= start_date)
    if end_date is not None:
        conditions.append(Income.income_date <= end_date)

    total_stmt = select(func.count(Income.id)).where(*conditions)
    total = int(db.scalar(total_stmt) or 0)

    items_stmt = (
        select(Income)
        .where(*conditions)
        .order_by(Income.income_date.desc(), Income.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(db.scalars(items_stmt).all()), total


def get_income(db: Session, income_id: uuid.UUID, user_id: uuid.UUID) -> Income | None:
    """Fetch a single user-owned income entry."""
    return db.scalar(select(Income).where(Income.id == income_id, Income.user_id == user_id))


def create_income(
    db: Session,
    *,
    user_id: uuid.UUID,
    source: str,
    amount: Decimal,
    income_date: date,
    description: str,
    tags: list[str] | None = None,
) -> Income:
    """Insert a new income entry."""
    inc = Income(
        user_id=user_id,
        source=source,
        amount=amount,
        income_date=income_date,
        description=description,
        tags=tags or [],
    )
    db.add(inc)
    db.flush()
    db.refresh(inc)
    return inc


def get_total_income(db: Session, user_id: uuid.UUID, up_to_date: date | None = None) -> Decimal:
    """Return sum of all income for user_id (optionally up to a date)."""
    stmt = select(func.coalesce(func.sum(Income.amount), 0)).where(Income.user_id == user_id)
    if up_to_date is not None:
        stmt = stmt.where(Income.income_date <= up_to_date)
    return Decimal(str(db.scalar(stmt) or 0))


def get_total_expenses(db: Session, user_id: uuid.UUID, before_date: date | None = None) -> Decimal:
    """Return sum of all expenses for user_id (optionally strictly before a date)."""
    stmt = select(func.coalesce(func.sum(Expense.amount), 0)).where(Expense.user_id == user_id)
    if before_date is not None:
        stmt = stmt.where(Expense.expense_date < before_date)
    return Decimal(str(db.scalar(stmt) or 0))


def get_monthly_income_map(db: Session, user_id: uuid.UUID, year: int) -> dict[int, Decimal]:
    """Aggregate total income per month number (1..12) for a given year."""
    month_expr = extract("month", Income.income_date)
    stmt = (
        select(month_expr.label("m"), func.coalesce(func.sum(Income.amount), 0).label("total"))
        .where(Income.user_id == user_id, extract("year", Income.income_date) == year)
        .group_by(month_expr)
    )
    rows = db.execute(stmt).all()
    return {int(row.m): Decimal(str(row.total)) for row in rows}


def list_budgets(db: Session, user_id: uuid.UUID, month_start: date | None = None) -> list[Budget]:
    """List budgets for user_id, optionally filtered by month_start."""
    stmt = select(Budget).options(joinedload(Budget.category)).where(Budget.user_id == user_id)
    if month_start is not None:
        stmt = stmt.where(Budget.month == month_start)
    stmt = stmt.order_by(Budget.month.desc())
    return list(db.scalars(stmt).all())


def get_budget(db: Session, budget_id: uuid.UUID, user_id: uuid.UUID) -> Budget | None:
    """Fetch a single user-owned budget."""
    stmt = (
        select(Budget)
        .options(joinedload(Budget.category))
        .where(Budget.id == budget_id, Budget.user_id == user_id)
    )
    return db.scalar(stmt)


def get_budget_by_key(
    db: Session,
    *,
    user_id: uuid.UUID,
    category_id: uuid.UUID,
    month_start: date,
) -> Budget | None:
    """Fetch a budget by unique (user_id, category_id, month) key."""
    stmt = (
        select(Budget)
        .options(joinedload(Budget.category))
        .where(
            Budget.user_id == user_id,
            Budget.category_id == category_id,
            Budget.month == month_start,
        )
    )
    return db.scalar(stmt)


def create_budget(
    db: Session,
    *,
    user_id: uuid.UUID,
    category_id: uuid.UUID,
    month_start: date,
    limit_amount: Decimal,
) -> Budget:
    """Insert a monthly category budget."""
    budget = Budget(
        user_id=user_id,
        category_id=category_id,
        month=month_start,
        limit_amount=limit_amount,
    )
    db.add(budget)
    db.flush()
    db.refresh(budget)
    return budget


def list_alert_rules(db: Session, user_id: uuid.UUID, active_only: bool = False) -> list[AlertRule]:
    """List alert rules for user_id."""
    stmt = (
        select(AlertRule)
        .options(joinedload(AlertRule.category))
        .where(AlertRule.user_id == user_id)
    )
    if active_only:
        stmt = stmt.where(AlertRule.is_active.is_(True))
    stmt = stmt.order_by(AlertRule.threshold_percent.desc())
    return list(db.scalars(stmt).all())


def get_alert_rule(db: Session, rule_id: uuid.UUID, user_id: uuid.UUID) -> AlertRule | None:
    """Fetch a single user-owned alert rule."""
    stmt = (
        select(AlertRule)
        .options(joinedload(AlertRule.category))
        .where(AlertRule.id == rule_id, AlertRule.user_id == user_id)
    )
    return db.scalar(stmt)


def create_alert_rule(
    db: Session,
    *,
    user_id: uuid.UUID,
    category_id: uuid.UUID | None,
    threshold_percent: int,
    is_active: bool = True,
) -> AlertRule:
    """Insert an alert rule."""
    rule = AlertRule(
        user_id=user_id,
        category_id=category_id,
        threshold_percent=threshold_percent,
        is_active=is_active,
    )
    db.add(rule)
    db.flush()
    return rule


def get_monthly_spend_map(db: Session, user_id: uuid.UUID, year: int) -> dict[int, Decimal]:
    """Aggregate total spending per month number (1..12) for a given year."""
    month_expr = extract("month", Expense.expense_date)
    stmt = (
        select(month_expr.label("m"), func.coalesce(func.sum(Expense.amount), 0).label("total"))
        .where(Expense.user_id == user_id, extract("year", Expense.expense_date) == year)
        .group_by(month_expr)
    )
    rows = db.execute(stmt).all()
    return {int(row.m): Decimal(str(row.total)) for row in rows}


def get_spent_by_category(
    db: Session,
    *,
    user_id: uuid.UUID,
    start_date: date,
    end_date: date,
) -> dict[uuid.UUID, Decimal]:
    """Return total spent per category_id within [start_date, end_date]."""
    stmt = (
        select(Expense.category_id, func.coalesce(func.sum(Expense.amount), 0).label("spent"))
        .where(
            Expense.user_id == user_id,
            Expense.expense_date >= start_date,
            Expense.expense_date <= end_date,
        )
        .group_by(Expense.category_id)
    )
    rows = db.execute(stmt).all()
    return {row.category_id: Decimal(str(row.spent)) for row in rows}


def list_savings_goals(db: Session, user_id: uuid.UUID) -> list[SavingsGoal]:
    """List user savings goals with contributions eager-loaded."""
    stmt = (
        select(SavingsGoal)
        .options(joinedload(SavingsGoal.contributions))
        .where(SavingsGoal.user_id == user_id)
        .order_by(SavingsGoal.created_at.desc())
    )
    return list(db.scalars(stmt).unique().all())


def get_savings_goal(db: Session, goal_id: uuid.UUID, user_id: uuid.UUID) -> SavingsGoal | None:
    """Fetch a single user-owned savings goal with contributions."""
    stmt = (
        select(SavingsGoal)
        .options(joinedload(SavingsGoal.contributions))
        .where(SavingsGoal.id == goal_id, SavingsGoal.user_id == user_id)
    )
    return db.scalar(stmt)


def create_savings_goal(
    db: Session,
    *,
    user_id: uuid.UUID,
    name: str,
    target_amount: Decimal,
    target_date: date | None,
) -> SavingsGoal:
    """Insert a savings goal."""
    goal = SavingsGoal(
        user_id=user_id,
        name=name,
        target_amount=target_amount,
        target_date=target_date,
    )
    db.add(goal)
    db.flush()
    return goal


def create_savings_contribution(
    db: Session,
    *,
    goal_id: uuid.UUID,
    amount: Decimal,
    contributed_on: date,
    note: str,
) -> SavingsContribution:
    """Insert a contribution toward a savings goal."""
    contrib = SavingsContribution(
        goal_id=goal_id,
        amount=amount,
        contributed_on=contributed_on,
        note=note,
    )
    db.add(contrib)
    db.flush()
    return contrib
