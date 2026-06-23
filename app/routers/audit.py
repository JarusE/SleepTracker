from fastapi import APIRouter, Depends, Query
from sqlmodel import Session
from typing import List
from app.core.auth import get_current_admin_user, User, get_session
from app.services.audit_service import get_audit_logs
from app.domain.models import AuditLog

router = APIRouter(prefix="/audit", tags=["Audit"])


@router.get("/logs")
def list_audit_logs(
    session: Session = Depends(get_session),
    admin: User = Depends(get_current_admin_user),
    user_id: int | None = Query(None),
    action: str | None = Query(None),
    resource_type: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
):
    offset = (page - 1) * page_size
    logs = get_audit_logs(
        session=session,
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        limit=page_size,
        offset=offset,
    )
    from sqlmodel import select, func, and_

    count_query = select(func.count(AuditLog.id))
    if user_id:
        count_query = count_query.where(AuditLog.user_id == user_id)
    if action:
        count_query = count_query.where(AuditLog.action == action)
    if resource_type:
        count_query = count_query.where(AuditLog.resource_type == resource_type)
    total = session.exec(count_query).one()
    pages = (total + page_size - 1) // page_size if total > 0 else 0
    return {
        "items": logs,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": pages,
    }
