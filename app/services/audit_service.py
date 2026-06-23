import json
import logging
from datetime import datetime
from sqlmodel import Session, select
from typing import Optional, Dict, Any
from app.domain.models import AuditLog, User

logger = logging.getLogger(__name__)


def log_audit_event(
    session: Session,
    user_id: int,
    action: str,
    resource_type: str,
    resource_id: Optional[int] = None,
    details: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    request_id: Optional[str] = None,
):
    try:
        audit_log = AuditLog(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=json.dumps(details) if details else None,
            ip_address=ip_address,
            user_agent=user_agent,
            request_id=request_id,
            created_at=datetime.utcnow(),
        )
        session.add(audit_log)
        session.commit()
        logger.info(
            "Audit event",
            extra={
                "audit_action": action,
                "user_id": user_id,
                "resource_type": resource_type,
                "resource_id": resource_id,
            },
        )
    except Exception as e:
        logger.error(f"Failed to log audit event: {e}", exc_info=True)
        session.rollback()


def get_audit_logs(
    session: Session,
    user_id: Optional[int] = None,
    action: Optional[str] = None,
    resource_type: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
) -> list[AuditLog]:
    query = select(AuditLog)
    if user_id:
        query = query.where(AuditLog.user_id == user_id)
    if action:
        query = query.where(AuditLog.action == action)
    if resource_type:
        query = query.where(AuditLog.resource_type == resource_type)
    query = query.order_by(AuditLog.created_at.desc()).limit(limit).offset(offset)
    return list(session.exec(query).all())
