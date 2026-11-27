# audit trail helpers

import logging
from typing import Optional

from shared.client import call
from shared.dependencies import CurrentUser

logger = logging.getLogger("audit")


def record(user: Optional[CurrentUser], action: str, entity: Optional[str] = None,
           entity_id: Optional[int] = None, detail: Optional[str] = None) -> None:
    entry = {"user_id": user.id if user else None, "action": action, "entity": entity,
             "entity_id": entity_id, "detail": detail}
    logger.info("AUDIT %s", entry)
    try:
        call("auth", "POST", "/internal/audit", json=entry)
    except Exception:
        logger.exception("Could not store audit entry %s", entry)
