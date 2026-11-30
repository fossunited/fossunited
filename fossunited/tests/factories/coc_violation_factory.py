from typing import Any

from frappe.utils import today
from frappe_factory_bot.frappe_factory_bot.base_factory import BaseFactory

from fossunited.doctype_ids import COC_VIOLATION
from fossunited.foss_profiles.doctype.coc_violation.coc_violation import CoCViolation


class CoCViolationFactory(BaseFactory[CoCViolation]):
    """Pass `emails` or `users` as overrides; an entry needs one to save."""

    doctype = COC_VIOLATION

    @property
    def default_attributes(self) -> dict[str, Any]:
        return {
            "full_name": "Test Person",
            "violation_date": today(),
            "reason": "Test",
            "status": "Block",
        }
