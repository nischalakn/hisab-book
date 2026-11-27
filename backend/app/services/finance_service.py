"""Business logic for categories, expenses, income, budgets, alerts, reports, exports, and savings."""

import calendar
import csv
from datetime import date
from decimal import Decimal
import io
import uuid
from fastapi import HTTPException, status
from fpdf import FPDF
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.auth import Login
from app.models.finance import AlertRule, Budget, Category, Expense, Income, SavingsGoal
from app.repositories import finance_repo
from app.schemas.finance import (
    AlertItem,
    AlertRuleCreate,
    AlertRuleOut,
    AlertRuleUpdate,
    BudgetCopyResponse,
    BudgetCreate,
    BudgetOut,
    BudgetUpdate,
    BudgetVsSpendItem,
    CategoryBreakdownItem,
    CategoryCreate,
    CategoryOut,
    CategoryUpdate,
    ComprehensiveReportOut,
    ContributionCreate,
    ContributionOut,
    ExpenseCreate,
    ExpenseOut,
    ExpensePageOut,
    ExpenseUpdate,
    IncomeCreate,
    IncomeOut,
    IncomePageOut,
    IncomeUpdate,
    MonthlyCashflowItem,
    MonthlyTotalItem,
    SavingsGoalCreate,
    SavingsGoalOut,
    SavingsGoalUpdate,
    TagBreakdownItem,
    WalletSummaryOut,
)


def parse_month_str(month_str: str) -> tuple[date, date]:
    """Parse 'YYYY-MM' into (first_day_of_month, last_day_of_month)."""
    try:
        year_s, month_s = month_str.split("-")
        year, month = int(year_s), int(month_s)
        last_day = calendar.monthrange(year, month)[1]
        return date(year, month, 1), date(year, month, last_day)
    except (ValueError, calendar.IllegalMonthError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Month must be in YYYY-MM format",
        ) from exc


def _normalize_tags(tags: list[str] | None) -> list[str]:
    """Strip, lowercase, and deduplicate tags preserving order."""
    if not tags:
        return []
    seen: set[str] = set()
    cleaned: list[str] = []
    for raw in tags:
        tag = raw.strip().lstrip("#").lower()
        if tag and tag not in seen:
            seen.add(tag)
            cleaned.append(tag)
    return cleaned


def _category_to_out(cat: Category) -> CategoryOut:
    return CategoryOut(
        id=cat.id,
        user_id=cat.user_id,
        name=cat.name,
        icon=cat.icon,
        color=cat.color,
        is_default=cat.user_id is None,
    )


def list_categories(db: Session, user_id: uuid.UUID) -> list[CategoryOut]:
    """List system default and user-owned categories."""
    return [_category_to_out(c) for c in finance_repo.list_categories(db, user_id)]


def create_category(db: Session, user_id: uuid.UUID, payload: CategoryCreate) -> CategoryOut:
    """Create a custom category for the authenticated user."""
    try:
        cat = finance_repo.create_category(
            db,
            user_id=user_id,
            name=payload.name.strip(),
            icon=payload.icon,
            color=payload.color,
        )
        db.commit()
        db.refresh(cat)
        return _category_to_out(cat)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Category with this name already exists",
        ) from exc


def update_category(
    db: Session,
    user_id: uuid.UUID,
    category_id: uuid.UUID,
    payload: CategoryUpdate,
) -> CategoryOut:
    """Update a user-owned category (system defaults cannot be modified)."""
    cat = finance_repo.get_owned_category(db, category_id, user_id)
    if cat is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found or not editable")
    if payload.name is not None:
        cat.name = payload.name.strip()
    if payload.icon is not None:
        cat.icon = payload.icon
    if payload.color is not None:
        cat.color = payload.color
    try:
        db.commit()
        db.refresh(cat)
        return _category_to_out(cat)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Category name already exists") from exc


def delete_category(db: Session, user_id: uuid.UUID, category_id: uuid.UUID) -> None:
    """Delete a user-owned category if no expenses reference it."""
    cat = finance_repo.get_owned_category(db, category_id, user_id)
    if cat is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found or not deletable")
    try:
        db.delete(cat)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Category is referenced by existing expenses",
        ) from exc


def _expense_to_out(exp: Expense) -> ExpenseOut:
    return ExpenseOut(
        id=exp.id,
        user_id=exp.user_id,
        category_id=exp.category_id,
        category_name=exp.category.name if exp.category else "",
        category_color=exp.category.color if exp.category else "#64748b",
        amount=exp.amount,
        expense_date=exp.expense_date,
        description=exp.description,
        tags=exp.tags or [],
    )


def list_expenses(
    db: Session,
    *,
    user_id: uuid.UUID,
    month: str | None = None,
    category_id: uuid.UUID | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    page: int = 1,
    page_size: int = 20,
) -> ExpensePageOut:
    """List paginated personal expenses with optional month/category/date filters."""
    if month:
        start_date, end_date = parse_month_str(month)
    items, total = finance_repo.list_expenses(
        db,
        user_id=user_id,
        start_date=start_date,
        end_date=end_date,
        category_id=category_id,
        page=page,
        page_size=page_size,
    )
    return ExpensePageOut(
        items=[_expense_to_out(e) for e in items],
        total=total,
        page=page,
        page_size=page_size,
    )


def create_expense(db: Session, user_id: uuid.UUID, payload: ExpenseCreate) -> ExpenseOut:
    """Create a personal expense after verifying category access."""
    cat = finance_repo.get_accessible_category(db, payload.category_id, user_id)
    if cat is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    exp = finance_repo.create_expense(
        db,
        user_id=user_id,
        category_id=payload.category_id,
        amount=payload.amount,
        expense_date=payload.expense_date,
        description=payload.description,
        tags=_normalize_tags(payload.tags),
    )
    db.commit()
    loaded = finance_repo.get_expense(db, exp.id, user_id)
    return _expense_to_out(loaded or exp)


def update_expense(
    db: Session,
    user_id: uuid.UUID,
    expense_id: uuid.UUID,
    payload: ExpenseUpdate,
) -> ExpenseOut:
    """Update a user-owned expense."""
    exp = finance_repo.get_expense(db, expense_id, user_id)
    if exp is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Expense not found")
    if payload.category_id is not None:
        if finance_repo.get_accessible_category(db, payload.category_id, user_id) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
        exp.category_id = payload.category_id
    if payload.amount is not None:
        exp.amount = payload.amount
    if payload.expense_date is not None:
        exp.expense_date = payload.expense_date
    if payload.description is not None:
        exp.description = payload.description
    if payload.tags is not None:
        exp.tags = _normalize_tags(payload.tags)
    db.commit()
    loaded = finance_repo.get_expense(db, exp.id, user_id)
    return _expense_to_out(loaded or exp)


def delete_expense(db: Session, user_id: uuid.UUID, expense_id: uuid.UUID) -> None:
    """Delete a user-owned expense."""
    exp = finance_repo.get_expense(db, expense_id, user_id)
    if exp is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Expense not found")
    db.delete(exp)
    db.commit()


def _income_to_out(inc: Income) -> IncomeOut:
    return IncomeOut(
        id=inc.id,
        user_id=inc.user_id,
        source=inc.source,
        amount=inc.amount,
        income_date=inc.income_date,
        description=inc.description,
        tags=inc.tags or [],
    )


def list_incomes(
    db: Session,
    *,
    user_id: uuid.UUID,
    month: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    page: int = 1,
    page_size: int = 20,
) -> IncomePageOut:
    """List paginated income entries with optional month/date filters."""
    if month:
        start_date, end_date = parse_month_str(month)
    items, total = finance_repo.list_incomes(
        db,
        user_id=user_id,
        start_date=start_date,
        end_date=end_date,
        page=page,
        page_size=page_size,
    )
    return IncomePageOut(
        items=[_income_to_out(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
    )


def create_income(db: Session, user_id: uuid.UUID, payload: IncomeCreate) -> IncomeOut:
    """Create a personal income entry."""
    inc = finance_repo.create_income(
        db,
        user_id=user_id,
        source=payload.source.strip(),
        amount=payload.amount,
        income_date=payload.income_date,
        description=payload.description,
        tags=_normalize_tags(payload.tags),
    )
    db.commit()
    return _income_to_out(inc)


def update_income(
    db: Session,
    user_id: uuid.UUID,
    income_id: uuid.UUID,
    payload: IncomeUpdate,
) -> IncomeOut:
    """Update an existing income entry."""
    inc = finance_repo.get_income(db, income_id, user_id)
    if inc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Income entry not found")
    if payload.source is not None:
        inc.source = payload.source.strip()
    if payload.amount is not None:
        inc.amount = payload.amount
    if payload.income_date is not None:
        inc.income_date = payload.income_date
    if payload.description is not None:
        inc.description = payload.description
    if payload.tags is not None:
        inc.tags = _normalize_tags(payload.tags)
    db.commit()
    db.refresh(inc)
    return _income_to_out(inc)


def delete_income(db: Session, user_id: uuid.UUID, income_id: uuid.UUID) -> None:
    """Delete an income entry."""
    inc = finance_repo.get_income(db, income_id, user_id)
    if inc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Income entry not found")
    db.delete(inc)
    db.commit()


def get_wallet_summary(db: Session, user_id: uuid.UUID, month: str) -> WalletSummaryOut:
    """Compute overall wallet balance, monthly cashflow, savings rate, and max budget pool."""
    month_start, month_end = parse_month_str(month)

    total_income = finance_repo.get_total_income(db, user_id)
    total_expenses = finance_repo.get_total_expenses(db, user_id)
    wallet_balance = total_income - total_expenses

    incomes_month, _ = finance_repo.list_incomes(
        db, user_id=user_id, start_date=month_start, end_date=month_end, page=1, page_size=10000
    )
    expenses_month, _ = finance_repo.list_expenses(
        db, user_id=user_id, start_date=month_start, end_date=month_end, page=1, page_size=10000
    )
    monthly_income = sum((i.amount for i in incomes_month), Decimal("0.00"))
    monthly_expenses = sum((e.amount for e in expenses_month), Decimal("0.00"))
    monthly_net = monthly_income - monthly_expenses
    savings_rate = round(float(monthly_net / monthly_income * 100), 1) if monthly_income > 0 else 0.0

    # Max budget pool for `month` = total income received up to month_end minus expenses strictly before month_start.
    # This equals wallet balance before this month's expenses, so spending within budget doesn't shrink the cap mid-month.
    income_up_to_month = finance_repo.get_total_income(db, user_id, up_to_date=month_end)
    expenses_before_month = finance_repo.get_total_expenses(db, user_id, before_date=month_start)
    max_budget_pool = max(Decimal("0.00"), income_up_to_month - expenses_before_month)

    budgets = finance_repo.list_budgets(db, user_id, month_start)
    allocated_budget = sum((b.limit_amount for b in budgets), Decimal("0.00"))

    return WalletSummaryOut(
        total_income=total_income,
        total_expenses=total_expenses,
        wallet_balance=wallet_balance,
        monthly_income=monthly_income,
        monthly_expenses=monthly_expenses,
        monthly_net=monthly_net,
        savings_rate_percent=savings_rate,
        max_budget_pool=max_budget_pool,
        allocated_budget=allocated_budget,
    )


def _max_budget_pool_for_month(db: Session, user_id: uuid.UUID, month_start: date, month_end: date) -> Decimal:
    income_up_to = finance_repo.get_total_income(db, user_id, up_to_date=month_end)
    expenses_before = finance_repo.get_total_expenses(db, user_id, before_date=month_start)
    return max(Decimal("0.00"), income_up_to - expenses_before)


def _budget_to_out(budget: Budget) -> BudgetOut:
    return BudgetOut(
        id=budget.id,
        user_id=budget.user_id,
        category_id=budget.category_id,
        category_name=budget.category.name if budget.category else "",
        category_color=budget.category.color if budget.category else "#64748b",
        month=budget.month,
        limit_amount=budget.limit_amount,
    )


def list_budgets(db: Session, user_id: uuid.UUID, month: str | None = None) -> list[BudgetOut]:
    """List user budgets, optionally filtered by YYYY-MM."""
    month_start = parse_month_str(month)[0] if month else None
    return [_budget_to_out(b) for b in finance_repo.list_budgets(db, user_id, month_start)]


def create_or_upsert_budget(db: Session, user_id: uuid.UUID, payload: BudgetCreate) -> BudgetOut:
    """Create or update a monthly budget, enforcing that total budgets do not exceed wallet/income pool."""
    if finance_repo.get_accessible_category(db, payload.category_id, user_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    month_start, month_end = parse_month_str(payload.month)
    existing = finance_repo.get_budget_by_key(
        db,
        user_id=user_id,
        category_id=payload.category_id,
        month_start=month_start,
    )

    all_month_budgets = finance_repo.list_budgets(db, user_id, month_start)
    other_allocated = sum(
        (b.limit_amount for b in all_month_budgets if existing is None or b.id != existing.id),
        Decimal("0.00"),
    )
    max_pool = _max_budget_pool_for_month(db, user_id, month_start, month_end)
    if other_allocated + payload.limit_amount > max_pool:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Total monthly budget ({other_allocated + payload.limit_amount:.2f}) exceeds "
                f"available income/wallet balance ({max_pool:.2f}). Add income first."
            ),
        )

    if existing is not None:
        existing.limit_amount = payload.limit_amount
        db.commit()
        db.refresh(existing)
        return _budget_to_out(existing)

    budget = finance_repo.create_budget(
        db,
        user_id=user_id,
        category_id=payload.category_id,
        month_start=month_start,
        limit_amount=payload.limit_amount,
    )
    db.commit()
    loaded = finance_repo.get_budget(db, budget.id, user_id)
    return _budget_to_out(loaded or budget)


def update_budget(
    db: Session,
    user_id: uuid.UUID,
    budget_id: uuid.UUID,
    payload: BudgetUpdate,
) -> BudgetOut:
    """Update a budget's limit amount, enforcing the wallet/income pool cap."""
    budget = finance_repo.get_budget(db, budget_id, user_id)
    if budget is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Budget not found")

    month_start = budget.month
    last_day = calendar.monthrange(month_start.year, month_start.month)[1]
    month_end = date(month_start.year, month_start.month, last_day)

    all_month_budgets = finance_repo.list_budgets(db, user_id, month_start)
    other_allocated = sum((b.limit_amount for b in all_month_budgets if b.id != budget.id), Decimal("0.00"))
    max_pool = _max_budget_pool_for_month(db, user_id, month_start, month_end)
    if other_allocated + payload.limit_amount > max_pool:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Total monthly budget ({other_allocated + payload.limit_amount:.2f}) exceeds "
                f"available income/wallet balance ({max_pool:.2f})."
            ),
        )

    budget.limit_amount = payload.limit_amount
    db.commit()
    db.refresh(budget)
    return _budget_to_out(budget)


def delete_budget(db: Session, user_id: uuid.UUID, budget_id: uuid.UUID) -> None:
    """Delete a budget."""
    budget = finance_repo.get_budget(db, budget_id, user_id)
    if budget is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Budget not found")
    db.delete(budget)
    db.commit()


def copy_budgets(
    db: Session,
    user_id: uuid.UUID,
    from_month: str,
    to_month: str,
) -> BudgetCopyResponse:
    """Copy budgets from from_month to to_month within available wallet/income pool."""
    from_start, _ = parse_month_str(from_month)
    to_start, to_end = parse_month_str(to_month)
    if from_start == to_start:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Source and target months must differ",
        )

    source_budgets = finance_repo.list_budgets(db, user_id, from_start)
    target_budgets = finance_repo.list_budgets(db, user_id, to_start)
    existing_target = {b.category_id for b in target_budgets}
    current_allocated = sum((b.limit_amount for b in target_budgets), Decimal("0.00"))
    max_pool = _max_budget_pool_for_month(db, user_id, to_start, to_end)

    copied = 0
    skipped = 0
    for src in source_budgets:
        if src.category_id in existing_target or current_allocated + src.limit_amount > max_pool:
            skipped += 1
            continue
        finance_repo.create_budget(
            db,
            user_id=user_id,
            category_id=src.category_id,
            month_start=to_start,
            limit_amount=src.limit_amount,
        )
        current_allocated += src.limit_amount
        copied += 1

    db.commit()
    return BudgetCopyResponse(
        copied_count=copied,
        skipped_count=skipped,
        from_month=from_month,
        to_month=to_month,
    )


def _rule_to_out(rule: AlertRule) -> AlertRuleOut:
    return AlertRuleOut(
        id=rule.id,
        user_id=rule.user_id,
        category_id=rule.category_id,
        category_name=rule.category.name if rule.category else None,
        threshold_percent=rule.threshold_percent,
        is_active=rule.is_active,
    )


def list_alert_rules(db: Session, user_id: uuid.UUID) -> list[AlertRuleOut]:
    """List alert rules for user_id."""
    return [_rule_to_out(r) for r in finance_repo.list_alert_rules(db, user_id)]


def create_alert_rule(db: Session, user_id: uuid.UUID, payload: AlertRuleCreate) -> AlertRuleOut:
    """Create a custom alert rule."""
    if payload.category_id is not None:
        if finance_repo.get_accessible_category(db, payload.category_id, user_id) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    rule = finance_repo.create_alert_rule(
        db,
        user_id=user_id,
        category_id=payload.category_id,
        threshold_percent=payload.threshold_percent,
        is_active=payload.is_active,
    )
    db.commit()
    loaded = finance_repo.get_alert_rule(db, rule.id, user_id)
    return _rule_to_out(loaded or rule)


def update_alert_rule(
    db: Session,
    user_id: uuid.UUID,
    rule_id: uuid.UUID,
    payload: AlertRuleUpdate,
) -> AlertRuleOut:
    """Update an existing alert rule."""
    rule = finance_repo.get_alert_rule(db, rule_id, user_id)
    if rule is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert rule not found")
    if "category_id" in payload.model_fields_set:
        if payload.category_id is not None:
            if finance_repo.get_accessible_category(db, payload.category_id, user_id) is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
        rule.category_id = payload.category_id
    if payload.threshold_percent is not None:
        rule.threshold_percent = payload.threshold_percent
    if payload.is_active is not None:
        rule.is_active = payload.is_active
    db.commit()
    loaded = finance_repo.get_alert_rule(db, rule.id, user_id)
    return _rule_to_out(loaded or rule)


def delete_alert_rule(db: Session, user_id: uuid.UUID, rule_id: uuid.UUID) -> None:
    """Delete an alert rule."""
    rule = finance_repo.get_alert_rule(db, rule_id, user_id)
    if rule is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert rule not found")
    db.delete(rule)
    db.commit()


def get_monthly_total_report(db: Session, user_id: uuid.UUID, year: int) -> list[MonthlyTotalItem]:
    """Return 12 monthly total spend points for the requested year."""
    totals = finance_repo.get_monthly_spend_map(db, user_id, year)
    return [
        MonthlyTotalItem(
            month=f"{year}-{m:02d}",
            total_spent=totals.get(m, Decimal("0.00")),
        )
        for m in range(1, 13)
    ]


def get_budget_vs_spend_report(db: Session, user_id: uuid.UUID, month: str) -> list[BudgetVsSpendItem]:
    """Compute budget, spent, remaining, percent_used, and status per budgeted category."""
    month_start, month_end = parse_month_str(month)
    budgets = finance_repo.list_budgets(db, user_id, month_start)
    spent_map = finance_repo.get_spent_by_category(
        db,
        user_id=user_id,
        start_date=month_start,
        end_date=month_end,
    )
    active_rules = finance_repo.list_alert_rules(db, user_id, active_only=True)

    results: list[BudgetVsSpendItem] = []
    for b in budgets:
        spent = spent_map.get(b.category_id, Decimal("0.00"))
        remaining = b.limit_amount - spent
        percent_used = round(float(spent / b.limit_amount * 100), 2) if b.limit_amount > 0 else 0.0

        applicable_warning_thresholds = [
            r.threshold_percent
            for r in active_rules
            if r.threshold_percent < 100 and (r.category_id is None or r.category_id == b.category_id)
        ]
        warning_threshold = min(applicable_warning_thresholds) if applicable_warning_thresholds else 90

        if percent_used >= 100.0:
            status_label = "exceeded"
        elif percent_used >= warning_threshold:
            status_label = "warning"
        else:
            status_label = "ok"

        results.append(
            BudgetVsSpendItem(
                category_id=b.category_id,
                category_name=b.category.name if b.category else "",
                category_color=b.category.color if b.category else "#64748b",
                budget=b.limit_amount,
                spent=spent,
                remaining=remaining,
                percent_used=percent_used,
                status=status_label,
            )
        )
    return results


def get_comprehensive_report(
    db: Session,
    user_id: uuid.UUID,
    year: int,
    month: str,
) -> ComprehensiveReportOut:
    """Build full financial report: cashflow, savings rate, runway, category & tag breakdowns."""
    wallet = get_wallet_summary(db, user_id, month)
    spend_map = finance_repo.get_monthly_spend_map(db, user_id, year)
    inc_map = finance_repo.get_monthly_income_map(db, user_id, year)

    cashflow: list[MonthlyCashflowItem] = []
    non_zero_spend_months: list[Decimal] = []
    for m in range(1, 13):
        inc = inc_map.get(m, Decimal("0.00"))
        exp = spend_map.get(m, Decimal("0.00"))
        if exp > 0:
            non_zero_spend_months.append(exp)
        net = inc - exp
        rate = round(float(net / inc * 100), 1) if inc > 0 else 0.0
        cashflow.append(
            MonthlyCashflowItem(
                month=f"{year}-{m:02d}",
                income=inc,
                expense=exp,
                net=net,
                savings_rate_percent=rate,
            )
        )

    month_start, month_end = parse_month_str(month)
    month_expenses, _ = finance_repo.list_expenses(
        db, user_id=user_id, start_date=month_start, end_date=month_end, page=1, page_size=10000
    )

    cat_totals: dict[str, tuple[str, Decimal]] = {}
    tag_totals: dict[str, tuple[Decimal, int]] = {}
    grand_total = Decimal("0.00")

    for e in month_expenses:
        grand_total += e.amount
        cname = e.category.name if e.category else "Other"
        ccolor = e.category.color if e.category else "#64748b"
        prev_color, prev_amt = cat_totals.get(cname, (ccolor, Decimal("0.00")))
        cat_totals[cname] = (prev_color, prev_amt + e.amount)
        for tag in e.tags or []:
            t_amt, t_cnt = tag_totals.get(tag, (Decimal("0.00"), 0))
            tag_totals[tag] = (t_amt + e.amount, t_cnt + 1)

    category_breakdown = sorted(
        [
            CategoryBreakdownItem(
                category_name=name,
                color=color,
                total=amt,
                percent=round(float(amt / grand_total * 100), 1) if grand_total > 0 else 0.0,
            )
            for name, (color, amt) in cat_totals.items()
        ],
        key=lambda x: x.total,
        reverse=True,
    )

    tag_breakdown = sorted(
        [
            TagBreakdownItem(tag=t, total=amt, count=cnt)
            for t, (amt, cnt) in tag_totals.items()
        ],
        key=lambda x: x.total,
        reverse=True,
    )

    runway_months: float | None = None
    if non_zero_spend_months and wallet.wallet_balance > 0:
        avg_spend = sum(non_zero_spend_months, Decimal("0.00")) / len(non_zero_spend_months)
        if avg_spend > 0:
            runway_months = round(float(wallet.wallet_balance / avg_spend), 1)

    return ComprehensiveReportOut(
        year=year,
        month=month,
        wallet=wallet,
        monthly_cashflow=cashflow,
        budget_vs_spend=get_budget_vs_spend_report(db, user_id, month),
        category_breakdown=category_breakdown,
        tag_breakdown=tag_breakdown,
        runway_months=runway_months,
    )


def _build_statement_rows(
    db: Session,
    user_id: uuid.UUID,
    start_date: date,
    end_date: date,
) -> tuple[Decimal, list[dict], Decimal]:
    """Build chronological bank-statement ledger with running balance."""
    opening_balance = finance_repo.get_total_income(db, user_id, up_to_date=date.fromordinal(start_date.toordinal() - 1)) - finance_repo.get_total_expenses(db, user_id, before_date=start_date)

    incomes, _ = finance_repo.list_incomes(
        db, user_id=user_id, start_date=start_date, end_date=end_date, page=1, page_size=10000
    )
    expenses, _ = finance_repo.list_expenses(
        db, user_id=user_id, start_date=start_date, end_date=end_date, page=1, page_size=10000
    )

    entries: list[dict] = []
    for inc in incomes:
        entries.append(
            {
                "date": inc.income_date,
                "type": "CREDIT",
                "category": inc.source,
                "description": inc.description or inc.source,
                "tags": ", ".join(inc.tags or []),
                "credit": inc.amount,
                "debit": Decimal("0.00"),
            }
        )
    for exp in expenses:
        entries.append(
            {
                "date": exp.expense_date,
                "type": "DEBIT",
                "category": exp.category.name if exp.category else "Expense",
                "description": exp.description or (exp.category.name if exp.category else "Expense"),
                "tags": ", ".join(exp.tags or []),
                "credit": Decimal("0.00"),
                "debit": exp.amount,
            }
        )

    entries.sort(key=lambda r: (r["date"], r["type"] == "DEBIT"))

    running = opening_balance
    for row in entries:
        running = running + row["credit"] - row["debit"]
        row["balance"] = running

    return opening_balance, entries, running


def export_statement_csv(
    db: Session,
    user_id: uuid.UUID,
    start_date: date,
    end_date: date,
) -> str:
    """Export bank-style statement as CSV string."""
    opening, rows, closing = _build_statement_rows(db, user_id, start_date, end_date)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Date", "Type", "Category / Source", "Description", "Tags", "Credit", "Debit", "Running Balance"])
    writer.writerow([start_date.isoformat(), "OPENING", "-", "Opening Balance", "", "", "", f"{opening:.2f}"])
    for r in rows:
        writer.writerow(
            [
                r["date"].isoformat(),
                r["type"],
                r["category"],
                r["description"],
                r["tags"],
                f"{r['credit']:.2f}" if r["credit"] > 0 else "",
                f"{r['debit']:.2f}" if r["debit"] > 0 else "",
                f"{r['balance']:.2f}",
            ]
        )
    writer.writerow([end_date.isoformat(), "CLOSING", "-", "Closing Balance", "", "", "", f"{closing:.2f}"])
    return buf.getvalue()


def export_statement_pdf(
    db: Session,
    user: Login,
    start_date: date,
    end_date: date,
) -> bytes:
    """Generate a clean Bank E-Statement PDF report using fpdf2."""
    opening, rows, closing = _build_statement_rows(db, user.id, start_date, end_date)
    total_credit = sum((r["credit"] for r in rows), Decimal("0.00"))
    total_debit = sum((r["debit"] for r in rows), Decimal("0.00"))
    currency = user.profile.currency if user.profile else "INR"
    display_name = user.profile.display_name if user.profile else user.username

    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "Hisab Book - Account E-Statement", ln=True)

    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, f"Account Holder: {display_name} (@{user.username})   Currency: {currency}", ln=True)
    pdf.cell(0, 6, f"Statement Period: {start_date.isoformat()} to {end_date.isoformat()}", ln=True)
    pdf.ln(3)

    pdf.set_fill_color(241, 245, 249)
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(47, 8, f"Opening: {opening:.2f}", border=1, fill=True)
    pdf.cell(47, 8, f"Total Credits: +{total_credit:.2f}", border=1, fill=True)
    pdf.cell(47, 8, f"Total Debits: -{total_debit:.2f}", border=1, fill=True)
    pdf.cell(49, 8, f"Closing: {closing:.2f}", border=1, fill=True, ln=True)
    pdf.ln(4)

    # Table Header
    pdf.set_fill_color(79, 70, 229)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 8.5)
    col_w = [22, 16, 30, 56, 22, 22, 22]
    headers = ["Date", "Type", "Category", "Description", "Credit", "Debit", "Balance"]
    for w, h in zip(col_w, headers):
        pdf.cell(w, 8, h, border=1, fill=True)
    pdf.ln()

    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "", 8)
    for r in rows:
        desc = (r["description"] or "-")[:32]
        cat = (r["category"] or "-")[:17]
        pdf.cell(col_w[0], 7, r["date"].isoformat(), border=1)
        pdf.cell(col_w[1], 7, r["type"], border=1)
        pdf.cell(col_w[2], 7, cat, border=1)
        pdf.cell(col_w[3], 7, desc, border=1)
        pdf.cell(col_w[4], 7, f"{r['credit']:.2f}" if r["credit"] > 0 else "-", border=1, align="R")
        pdf.cell(col_w[5], 7, f"{r['debit']:.2f}" if r["debit"] > 0 else "-", border=1, align="R")
        pdf.cell(col_w[6], 7, f"{r['balance']:.2f}", border=1, align="R", ln=True)

    if not rows:
        pdf.cell(sum(col_w), 8, "No transactions recorded in this period.", border=1, align="C", ln=True)

    return bytes(pdf.output())


def get_active_alerts(db: Session, user_id: uuid.UUID, month: str) -> list[AlertItem]:
    """Evaluate active alert rules against budgets & spending for the given month."""
    month_start, month_end = parse_month_str(month)
    budgets = finance_repo.list_budgets(db, user_id, month_start)
    spent_map = finance_repo.get_spent_by_category(
        db,
        user_id=user_id,
        start_date=month_start,
        end_date=month_end,
    )
    active_rules = finance_repo.list_alert_rules(db, user_id, active_only=True)

    alerts: list[AlertItem] = []
    for b in budgets:
        spent = spent_map.get(b.category_id, Decimal("0.00"))
        if b.limit_amount <= 0:
            continue
        percent_used = round(float(spent / b.limit_amount * 100), 2)
        cat_name = b.category.name if b.category else "Category"

        triggered_rules = [
            r
            for r in active_rules
            if (r.category_id is None or r.category_id == b.category_id)
            and percent_used >= r.threshold_percent
        ]
        if not triggered_rules:
            continue

        top_rule = max(triggered_rules, key=lambda r: r.threshold_percent)
        if percent_used >= 100.0 or top_rule.threshold_percent >= 100:
            severity = "exceeded"
            message = f"{cat_name} budget exceeded ({percent_used:.1f}% used)"
        else:
            severity = "warning"
            left_pct = max(0.0, round(100.0 - percent_used, 1))
            message = f"Only {left_pct:.1f}% of {cat_name} budget left ({percent_used:.1f}% used)"

        alerts.append(
            AlertItem(
                category_id=b.category_id,
                category_name=cat_name,
                threshold_percent=top_rule.threshold_percent,
                percent_used=percent_used,
                budget=b.limit_amount,
                spent=spent,
                severity=severity,
                message=message,
            )
        )

    alerts.sort(key=lambda a: (a.severity != "exceeded", -a.percent_used))
    return alerts


def _goal_to_out(goal: SavingsGoal) -> SavingsGoalOut:
    total_saved = sum((c.amount for c in goal.contributions), Decimal("0.00"))
    progress_percent = (
        round(min(100.0, float(total_saved / goal.target_amount * 100)), 2)
        if goal.target_amount > 0
        else 0.0
    )
    contribs = sorted(goal.contributions, key=lambda c: c.contributed_on, reverse=True)
    return SavingsGoalOut(
        id=goal.id,
        user_id=goal.user_id,
        name=goal.name,
        target_amount=goal.target_amount,
        target_date=goal.target_date,
        total_saved=total_saved,
        progress_percent=progress_percent,
        contributions=[ContributionOut.model_validate(c) for c in contribs],
    )


def list_savings_goals(db: Session, user_id: uuid.UUID) -> list[SavingsGoalOut]:
    """List user savings goals with progress percentage."""
    return [_goal_to_out(g) for g in finance_repo.list_savings_goals(db, user_id)]


def create_savings_goal(db: Session, user_id: uuid.UUID, payload: SavingsGoalCreate) -> SavingsGoalOut:
    """Create a savings goal."""
    goal = finance_repo.create_savings_goal(
        db,
        user_id=user_id,
        name=payload.name.strip(),
        target_amount=payload.target_amount,
        target_date=payload.target_date,
    )
    db.commit()
    loaded = finance_repo.get_savings_goal(db, goal.id, user_id)
    return _goal_to_out(loaded or goal)


def update_savings_goal(
    db: Session,
    user_id: uuid.UUID,
    goal_id: uuid.UUID,
    payload: SavingsGoalUpdate,
) -> SavingsGoalOut:
    """Update a savings goal."""
    goal = finance_repo.get_savings_goal(db, goal_id, user_id)
    if goal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Savings goal not found")
    if payload.name is not None:
        goal.name = payload.name.strip()
    if payload.target_amount is not None:
        goal.target_amount = payload.target_amount
    if "target_date" in payload.model_fields_set:
        goal.target_date = payload.target_date
    db.commit()
    loaded = finance_repo.get_savings_goal(db, goal.id, user_id)
    return _goal_to_out(loaded or goal)


def delete_savings_goal(db: Session, user_id: uuid.UUID, goal_id: uuid.UUID) -> None:
    """Delete a savings goal and its contributions."""
    goal = finance_repo.get_savings_goal(db, goal_id, user_id)
    if goal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Savings goal not found")
    db.delete(goal)
    db.commit()


def add_savings_contribution(
    db: Session,
    user_id: uuid.UUID,
    goal_id: uuid.UUID,
    payload: ContributionCreate,
) -> SavingsGoalOut:
    """Add a contribution to a savings goal and return the updated goal."""
    goal = finance_repo.get_savings_goal(db, goal_id, user_id)
    if goal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Savings goal not found")
    finance_repo.create_savings_contribution(
        db,
        goal_id=goal.id,
        amount=payload.amount,
        contributed_on=payload.contributed_on,
        note=payload.note,
    )
    db.commit()
    db.expire_all()
    loaded = finance_repo.get_savings_goal(db, goal.id, user_id)
    return _goal_to_out(loaded or goal)
