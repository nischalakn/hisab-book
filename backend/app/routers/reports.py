"""Spending, cashflow, comprehensive reporting, and CSV/PDF statement export endpoints."""

from datetime import date
from typing import Literal
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database import get_db
from app.models.auth import Login
from app.schemas.finance import (
    BudgetVsSpendItem,
    ComprehensiveReportOut,
    MonthlyTotalItem,
    WalletSummaryOut,
)
from app.services import finance_service

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/monthly-total", response_model=list[MonthlyTotalItem])
def monthly_total(
    year: int = Query(default_factory=lambda: date.today().year, ge=2000, le=2100),
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MonthlyTotalItem]:
    """Return total spending per month for a calendar year."""
    return finance_service.get_monthly_total_report(db, current_user.id, year)


@router.get("/budget-vs-spend", response_model=list[BudgetVsSpendItem])
def budget_vs_spend(
    month: str = Query(default_factory=lambda: date.today().strftime("%Y-%m"), pattern=r"^\d{4}-\d{2}$"),
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[BudgetVsSpendItem]:
    """Return budget vs actual spending per budgeted category for YYYY-MM."""
    return finance_service.get_budget_vs_spend_report(db, current_user.id, month)


@router.get("/wallet-summary", response_model=WalletSummaryOut)
def wallet_summary(
    month: str = Query(default_factory=lambda: date.today().strftime("%Y-%m"), pattern=r"^\d{4}-\d{2}$"),
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WalletSummaryOut:
    """Return wallet balance, monthly cashflow, savings rate, and max budget pool."""
    return finance_service.get_wallet_summary(db, current_user.id, month)


@router.get("/comprehensive", response_model=ComprehensiveReportOut)
def comprehensive_report(
    year: int = Query(default_factory=lambda: date.today().year, ge=2000, le=2100),
    month: str = Query(default_factory=lambda: date.today().strftime("%Y-%m"), pattern=r"^\d{4}-\d{2}$"),
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ComprehensiveReportOut:
    """Return full cashflow, savings rate, runway, category, and tag analytics."""
    return finance_service.get_comprehensive_report(db, current_user.id, year, month)


@router.get("/export")
def export_statement(
    format: Literal["csv", "pdf"] = Query(default="csv"),
    start_date: date = Query(default_factory=lambda: date.today().replace(day=1)),
    end_date: date = Query(default_factory=date.today),
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Export a bank-style e-statement as CSV or PDF for the selected date range."""
    if format == "csv":
        content = finance_service.export_statement_csv(db, current_user.id, start_date, end_date)
        return Response(
            content=content,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="hisab-statement-{start_date}-{end_date}.csv"'},
        )
    pdf_bytes = finance_service.export_statement_pdf(db, current_user, start_date, end_date)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="hisab-statement-{start_date}-{end_date}.pdf"'},
    )
