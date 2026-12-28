# Copyright (c) 2023, Frappe x FOSSUnited and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


def parse_schedule_speakers(raw: str | None) -> list[dict]:
    """Speakers typed on a schedule row, in the same shape as CFP speakers.

    Expects the documented {"speakers": [{name, image, profile}]} format.
    Raises ValueError for invalid JSON and ValidationError for a wrong shape.
    """
    if not raw:
        return []
    data = frappe.parse_json(raw)
    data = data.get("speakers") if isinstance(data, dict) else None
    if not isinstance(data, list) or not all(isinstance(speaker, dict) for speaker in data):
        frappe.throw(_("Speakers must be a list of speaker objects"))
    return [
        {
            "full_name": speaker.get("name") or "",
            "designation": speaker.get("designation") or "",
            "organization": speaker.get("organization") or "",
            "photo": _checked_url(speaker.get("image"), "photo URL"),
            "social_link": _checked_url(speaker.get("profile"), "social link"),
        }
        for speaker in data
        if speaker.get("name")
    ]


def _checked_url(value, label: str) -> str:
    """Only site paths and http(s) links, so a `javascript:` URL never reaches a page."""
    url = str(value or "")
    if url and not url.startswith(("/", "http://", "https://")):
        frappe.throw(_("Speaker {0} must be a site path or an http(s) link").format(label))
    return url


class FOSSEventSchedule(Document):
    # begin: auto-generated types
    # This code is auto-generated. Do not modify anything in this block.

    from typing import TYPE_CHECKING

    if TYPE_CHECKING:
        from frappe.types import DF

        category: DF.Literal[
            "Talk",
            "Lightning Talk",
            "Workshop",
            "Panel Discussion",
            "Opening Note",
            "Invited Talk",
            "Birds of Feather(BoF)",
            "Break",
            "Other",
        ]
        end_time: DF.Time | None
        hall: DF.Data | None
        linked_cfp: DF.Link | None
        other_category: DF.Data | None
        parent: DF.Data
        parentfield: DF.Data
        parenttype: DF.Data
        scheduled_date: DF.Date | None
        speakers: DF.JSON | None
        start_time: DF.Time | None
        talk_video: DF.Data | None
        title: DF.Data | None
    # end: auto-generated types

    pass
