"""Alert rules CRUD and active monthly alerts endpoints."""

from datetime import date
import uuid
from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database import get_db
from app.models.auth import Login
from app.schemas.finance import AlertItem, AlertRuleCreate, AlertRuleOut, AlertRuleUpdate
from app.services import finance_service

rules_router = APIRouter(prefix="/alert-rules", tags=["Alert Rules"])
alerts_router = APIRouter(prefix="/alerts", tags=["Alerts"])


@rules_router.get("", response_model=list[AlertRuleOut])
def list_alert_rules(
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AlertRuleOut]:
    """List alert rules configured by the authenticated user."""
    return finance_service.list_alert_rules(db, current_user.id)


@rules_router.post("", response_model=AlertRuleOut, status_code=status.HTTP_201_CREATED)
def create_alert_rule(
    payload: AlertRuleCreate,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AlertRuleOut:
    """Create a custom budget threshold alert rule."""
    return finance_service.create_alert_rule(db, current_user.id, payload)


@rules_router.put("/{rule_id}", response_model=AlertRuleOut)
def update_alert_rule(
    rule_id: uuid.UUID,
    payload: AlertRuleUpdate,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AlertRuleOut:
    """Update an alert rule."""
    return finance_service.update_alert_rule(db, current_user.id, rule_id, payload)


@rules_router.delete("/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_alert_rule(
    rule_id: uuid.UUID,
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete an alert rule."""
    finance_service.delete_alert_rule(db, current_user.id, rule_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@alerts_router.get("", response_model=list[AlertItem])
def get_alerts(
    month: str = Query(default_factory=lambda: date.today().strftime("%Y-%m"), pattern=r"^\d{4}-\d{2}$"),
    current_user: Login = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AlertItem]:
    """Compute active budget alerts for the specified month (YYYY-MM)."""
    return finance_service.get_active_alerts(db, current_user.id, month)
