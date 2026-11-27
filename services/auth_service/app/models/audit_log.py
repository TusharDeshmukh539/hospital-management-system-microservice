from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from services.auth_service.app.database import Base
from shared.models import utc_now


# one row per audited action
class AuditLog(Base):

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[Optional[int]] = mapped_column(Integer, index=True)  # none if not logged in
    action: Mapped[str] = mapped_column(String(50), index=True)  # action name
    entity: Mapped[Optional[str]] = mapped_column(String(50))  # entity name
    entity_id: Mapped[Optional[int]] = mapped_column(Integer)
    detail: Mapped[Optional[str]] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, index=True)
