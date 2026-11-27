"""Business logic for expense groups, splits, debt simplification, and settlements."""

from decimal import Decimal, ROUND_HALF_UP
import uuid
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.repositories import auth_repo, finance_repo, group_repo
from app.schemas.group import (
    BalanceTransferOut,
    ExpenseSplitOut,
    GroupAddMemberRequest,
    GroupCreate,
    GroupDetailOut,
    GroupMemberOut,
    GroupOut,
    SettlementCreate,
    SettlementOut,
    SharedExpenseCreate,
    SharedExpenseOut,
)


def _require_membership(db: Session, group_id: uuid.UUID, user_id: uuid.UUID) -> None:
    if not group_repo.is_group_member(db, group_id, user_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not a member of this group")


def list_groups(db: Session, user_id: uuid.UUID) -> list[GroupOut]:
    """List groups that the authenticated user belongs to."""
    groups = group_repo.list_user_groups(db, user_id)
    return [
        GroupOut(
            id=g.id,
            name=g.name,
            created_by=g.created_by,
            member_count=len(g.members),
        )
        for g in groups
    ]


def create_group(db: Session, user_id: uuid.UUID, payload: GroupCreate) -> GroupOut:
    """Create a new expense group with creator as first member."""
    group = group_repo.create_group(db, name=payload.name.strip(), created_by=user_id)
    db.commit()
    return GroupOut(id=group.id, name=group.name, created_by=group.created_by, member_count=1)


def get_group_detail(db: Session, user_id: uuid.UUID, group_id: uuid.UUID) -> GroupDetailOut:
    """Return full group detail including members, shared expenses, and settlements."""
    _require_membership(db, group_id, user_id)
    group = group_repo.get_group(db, group_id)
    if group is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Group not found")

    user_ids = {m.user_id for m in group.members}
    for e in group.shared_expenses:
        user_ids.add(e.paid_by)
        for s in e.splits:
            user_ids.add(s.user_id)
    for st in group.settlements:
        user_ids.add(st.from_user)
        user_ids.add(st.to_user)

    names = group_repo.get_usernames_map(db, user_ids)

    members_out = [
        GroupMemberOut(
            user_id=m.user_id,
            username=names.get(m.user_id, ("unknown", "Unknown"))[0],
            display_name=names.get(m.user_id, ("unknown", "Unknown"))[1],
            joined_at=m.joined_at,
        )
        for m in group.members
    ]

    expenses_out = [
        SharedExpenseOut(
            id=e.id,
            group_id=e.group_id,
            paid_by=e.paid_by,
            paid_by_username=names.get(e.paid_by, ("unknown", ""))[0],
            category_id=e.category_id,
            amount=e.amount,
            split_type=e.split_type,
            description=e.description,
            expense_date=e.expense_date,
            tags=e.tags or [],
            splits=[
                ExpenseSplitOut(
                    user_id=sp.user_id,
                    username=names.get(sp.user_id, ("unknown", ""))[0],
                    share_amount=sp.share_amount,
                    share_percent=sp.share_percent,
                )
                for sp in e.splits
            ],
        )
        for e in sorted(group.shared_expenses, key=lambda x: x.expense_date, reverse=True)
    ]

    settlements_out = [
        SettlementOut(
            id=st.id,
            group_id=st.group_id,
            from_user=st.from_user,
            from_username=names.get(st.from_user, ("unknown", ""))[0],
            to_user=st.to_user,
            to_username=names.get(st.to_user, ("unknown", ""))[0],
            amount=st.amount,
            settled_on=st.settled_on,
        )
        for st in sorted(group.settlements, key=lambda x: x.settled_on, reverse=True)
    ]

    return GroupDetailOut(
        id=group.id,
        name=group.name,
        created_by=group.created_by,
        members=members_out,
        shared_expenses=expenses_out,
        settlements=settlements_out,
    )


def add_member(
    db: Session,
    user_id: uuid.UUID,
    group_id: uuid.UUID,
    payload: GroupAddMemberRequest,
) -> GroupMemberOut:
    """Add an existing user to the group by username or user_id."""
    _require_membership(db, group_id, user_id)
    if payload.user_id is None and not payload.username:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Provide username or user_id",
        )

    target = (
        auth_repo.get_login_by_id(db, payload.user_id)
        if payload.user_id is not None
        else auth_repo.get_login_by_username(db, payload.username or "")
    )
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if group_repo.is_group_member(db, group_id, target.id):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User is already a group member")

    member = group_repo.add_group_member(db, group_id=group_id, user_id=target.id)
    db.commit()
    return GroupMemberOut(
        user_id=target.id,
        username=target.username,
        display_name=target.profile.display_name if target.profile else target.username,
        joined_at=member.joined_at,
    )


def _resolve_splits(
    *,
    amount: Decimal,
    split_type: str,
    member_ids: set[uuid.UUID],
    payload: SharedExpenseCreate,
) -> list[tuple[uuid.UUID, Decimal, Decimal | None]]:
    """Compute and validate (user_id, share_amount, share_percent) tuples."""
    if split_type == "equal":
        participants = payload.member_ids or list(member_ids)
        if not participants:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="No participants")
        if any(uid not in member_ids for uid in participants):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid group member")
        unique_participants = list(dict.fromkeys(participants))
        count = len(unique_participants)
        base = (amount / count).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        shares = [base] * count
        # Assign rounding remainder to the first participant so shares sum exactly to amount.
        remainder = amount - sum(shares)
        shares[0] += remainder
        return [(uid, shares[idx], None) for idx, uid in enumerate(unique_participants)]

    if not payload.splits:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="splits list is required for exact and percentage splits",
        )
    if any(sp.user_id not in member_ids for sp in payload.splits):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid group member")

    if split_type == "exact":
        resolved: list[tuple[uuid.UUID, Decimal, Decimal | None]] = []
        total = Decimal("0.00")
        for sp in payload.splits:
            if sp.share_amount is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="share_amount is required for exact split",
                )
            amt = sp.share_amount.quantize(Decimal("0.01"))
            total += amt
            resolved.append((sp.user_id, amt, None))
        if abs(total - amount) > Decimal("0.01"):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Exact split amounts ({total}) must equal expense amount ({amount})",
            )
        return resolved

    # percentage split
    total_pct = Decimal("0.00")
    resolved_pct: list[tuple[uuid.UUID, Decimal, Decimal | None]] = []
    for sp in payload.splits:
        if sp.share_percent is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="share_percent is required for percentage split",
            )
        total_pct += sp.share_percent
        share_amt = (amount * sp.share_percent / Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        resolved_pct.append((sp.user_id, share_amt, sp.share_percent))

    if abs(total_pct - Decimal("100")) > Decimal("0.01"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Split percentages ({total_pct}%) must sum to 100%",
        )
    diff = amount - sum(item[1] for item in resolved_pct)
    if diff != Decimal("0.00") and resolved_pct:
        u0, a0, p0 = resolved_pct[0]
        resolved_pct[0] = (u0, a0 + diff, p0)
    return resolved_pct


def add_shared_expense(
    db: Session,
    user_id: uuid.UUID,
    group_id: uuid.UUID,
    payload: SharedExpenseCreate,
) -> SharedExpenseOut:
    """Create a shared expense in a group with equal, exact, or percentage splits."""
    _require_membership(db, group_id, user_id)
    group = group_repo.get_group(db, group_id)
    if group is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Group not found")

    if finance_repo.get_accessible_category(db, payload.category_id, user_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")

    member_ids = {m.user_id for m in group.members}
    paid_by = payload.paid_by or user_id
    if paid_by not in member_ids:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Payer must be a group member")

    splits = _resolve_splits(
        amount=payload.amount,
        split_type=payload.split_type,
        member_ids=member_ids,
        payload=payload,
    )

    shared = group_repo.create_shared_expense(
        db,
        group_id=group_id,
        paid_by=paid_by,
        category_id=payload.category_id,
        amount=payload.amount,
        split_type=payload.split_type,
        description=payload.description,
        expense_date=payload.expense_date,
        tags=[t.strip().lower() for t in payload.tags if t.strip()],
        splits=splits,
    )
    db.commit()
    names = group_repo.get_usernames_map(db, member_ids)
    return SharedExpenseOut(
        id=shared.id,
        group_id=shared.group_id,
        paid_by=shared.paid_by,
        paid_by_username=names.get(shared.paid_by, ("unknown", ""))[0],
        category_id=shared.category_id,
        amount=shared.amount,
        split_type=shared.split_type,
        description=shared.description,
        expense_date=shared.expense_date,
        tags=shared.tags or [],
        splits=[
            ExpenseSplitOut(
                user_id=sp.user_id,
                username=names.get(sp.user_id, ("unknown", ""))[0],
                share_amount=sp.share_amount,
                share_percent=sp.share_percent,
            )
            for sp in shared.splits
        ],
    )


def get_group_balances(db: Session, user_id: uuid.UUID, group_id: uuid.UUID) -> list[BalanceTransferOut]:
    """Compute simplified who-owes-whom balances for a group."""
    _require_membership(db, group_id, user_id)
    group = group_repo.get_group(db, group_id)
    if group is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Group not found")

    net: dict[uuid.UUID, Decimal] = {m.user_id: Decimal("0.00") for m in group.members}

    # Positive net means the user is owed money; negative net means they owe money.
    for expense in group.shared_expenses:
        net[expense.paid_by] = net.get(expense.paid_by, Decimal("0.00")) + expense.amount
        for split in expense.splits:
            net[split.user_id] = net.get(split.user_id, Decimal("0.00")) - split.share_amount

    # Settlements transfer value from debtor (from_user) to creditor (to_user).
    for st in group.settlements:
        net[st.from_user] = net.get(st.from_user, Decimal("0.00")) + st.amount
        net[st.to_user] = net.get(st.to_user, Decimal("0.00")) - st.amount

    debtors = [[uid, -bal] for uid, bal in net.items() if bal < Decimal("-0.005")]
    creditors = [[uid, bal] for uid, bal in net.items() if bal > Decimal("0.005")]

    debtors.sort(key=lambda x: x[1], reverse=True)
    creditors.sort(key=lambda x: x[1], reverse=True)

    names = group_repo.get_usernames_map(db, set(net.keys()))
    transfers: list[BalanceTransferOut] = []

    i = 0
    j = 0
    while i < len(debtors) and j < len(creditors):
        debtor_id, debt_amt = debtors[i]
        creditor_id, credit_amt = creditors[j]
        transfer = min(debt_amt, credit_amt).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        if transfer > Decimal("0.00"):
            transfers.append(
                BalanceTransferOut(
                    from_user=debtor_id,
                    from_username=names.get(debtor_id, ("unknown", ""))[0],
                    to_user=creditor_id,
                    to_username=names.get(creditor_id, ("unknown", ""))[0],
                    amount=transfer,
                )
            )

        debtors[i][1] -= transfer
        creditors[j][1] -= transfer
        if debtors[i][1] <= Decimal("0.005"):
            i += 1
        if creditors[j][1] <= Decimal("0.005"):
            j += 1

    return transfers


def record_settlement(
    db: Session,
    user_id: uuid.UUID,
    group_id: uuid.UUID,
    payload: SettlementCreate,
) -> SettlementOut:
    """Record a settlement payment between two members of a group."""
    _require_membership(db, group_id, user_id)
    group = group_repo.get_group(db, group_id)
    if group is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Group not found")

    member_ids = {m.user_id for m in group.members}
    from_user = payload.from_user or user_id
    if from_user not in member_ids or payload.to_user not in member_ids:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Both users must be group members")
    if from_user == payload.to_user:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="from_user and to_user must differ")

    st = group_repo.create_settlement(
        db,
        group_id=group_id,
        from_user=from_user,
        to_user=payload.to_user,
        amount=payload.amount,
        settled_on=payload.settled_on,
    )
    db.commit()
    names = group_repo.get_usernames_map(db, {from_user, payload.to_user})
    return SettlementOut(
        id=st.id,
        group_id=st.group_id,
        from_user=st.from_user,
        from_username=names.get(st.from_user, ("unknown", ""))[0],
        to_user=st.to_user,
        to_username=names.get(st.to_user, ("unknown", ""))[0],
        amount=st.amount,
        settled_on=st.settled_on,
    )
