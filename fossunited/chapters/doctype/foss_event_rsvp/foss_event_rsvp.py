# Copyright (c) 2023, Frappe x FOSSUnited and contributors
# For license information, please see license.txt
import json
from urllib.parse import urlencode

import frappe
from frappe import _
from frappe.website.website_generator import WebsiteGenerator

from fossunited.chapters.doctype.foss_event_rsvp_submission.foss_event_rsvp_submission import (
    RSVP_ALLOWED_FIELDS,
)
from fossunited.doctype_ids import EVENT, EVENT_RSVP, RSVP_RESPONSE
from fossunited.fossunited.utils import get_ograph_url


class FOSSEventRSVP(WebsiteGenerator):
    # begin: auto-generated types
    # This code is auto-generated. Do not modify anything in this block.

    from typing import TYPE_CHECKING

    if TYPE_CHECKING:
        from frappe.types import DF

        from fossunited.fossunited.doctype.foss_custom_question.foss_custom_question import (
            FOSSCustomQuestion,
        )

        allow_edit: DF.Check
        chapter: DF.Data | None
        custom_questions: DF.Table[FOSSCustomQuestion]
        deadline: DF.Datetime | None
        event: DF.Link
        event_name: DF.Data | None
        is_closed: DF.Check
        is_published: DF.Check
        max_rsvp_count: DF.Int
        requires_host_approval: DF.Check
        route: DF.Data | None
        rsvp_description: DF.TextEditor | None
    # end: auto-generated types

    def before_save(self):
        self.set_route()

    def get_context(self, context):
        context.event = frappe.get_doc(EVENT, self.event)
        context.event_name = self.event_name
        og_url = get_ograph_url()
        if og_url:
            rsvp_params = urlencode(
                {
                    "event_name": context.event.event_name,
                    "event_chapter": context.event.chapter_name,
                }
            )
            context.image = f"{og_url}/gen/rsvp?{rsvp_params}"
        else:
            # Fall back to the parent event's OG image (RSVP belongs to an event).
            # meta_tags() supplies the site-wide default if the event has none.
            _, _, context.image = context.event.get_meta()
        is_guest = frappe.session.user in ("Guest", "Administrator")

        form_fields = [
            {
                "fieldname": "name1",
                "fieldtype": "Data",
                "label": "Full Name",
                "reqd": 1,
                "value": ""
                if is_guest
                else (frappe.get_value("User", frappe.session.user, "full_name") or ""),
            },
            {
                "fieldname": "email",
                "fieldtype": "Data",
                "label": "Email",
                "reqd": 1,
                "value": ""
                if is_guest
                else (frappe.get_value("User", frappe.session.user, "email") or ""),
            },
            {
                "fieldname": "im_a",
                "fieldtype": "Select",
                "label": "I'm a",
                "description": "Select your current profession",
                "options": "\nStudent\nProfessional\nOther",
                "reqd": 1,
            },
            {
                "fieldname": "subscribe_chapter_mailing",
                "fieldtype": "Check",
                "label": f"Yes, I'd like to receive email updates about future events from {self.chapter}.",
            },
        ]
        form_fields.extend(self.get_custom_questions())
        context.form_fields = form_fields

        context.already_rsvp = True if self.check_if_already_rsvp() else False
        context.submission_doctype = RSVP_RESPONSE
        if context.already_rsvp:
            context.submission = frappe.db.get_value(
                RSVP_RESPONSE,
                {
                    "linked_rsvp": self.name,
                    "submitted_by": frappe.session.user,
                },
            )

        context.event_concluded = context.event.status == "Concluded"
        context.rsvp_closed = self.is_rsvp_closed(context.event.event_end_date)
        context.rsvp_full = self.is_full()

        context.no_cache = 1

    def set_route(self):
        event_route = frappe.db.get_value(EVENT, self.event, "route")
        self.route = f"{event_route}/rsvp"

    def get_custom_questions(self):
        custom_questions = []
        for index, question in enumerate(self.custom_questions, start=1):
            custom_questions.append(
                {
                    "fieldname": "custom_question_" + str(index),
                    "fieldtype": question.type,
                    "label": question.question,
                    "options": question.options,
                    "reqd": question.is_mandatory or 0,
                    "description": question.description,
                }
            )
        return custom_questions

    def is_full(self) -> bool:
        if not self.max_rsvp_count:
            return False
        current_count = frappe.db.count(RSVP_RESPONSE, {"linked_rsvp": self.name})
        return current_count >= self.max_rsvp_count

    def is_rsvp_closed(self, event_end_date=None) -> bool:
        """Closed if the organiser closed it manually, or the deadline (default: event end) has passed."""
        if self.is_closed:
            return True
        cutoffs = [c for c in (self.deadline, event_end_date) if c]
        if not cutoffs:
            return False
        cutoff = min(frappe.utils.get_datetime(c) for c in cutoffs)
        return frappe.utils.now_datetime() > cutoff

    def check_if_already_rsvp(self):
        return frappe.db.exists(
            RSVP_RESPONSE,
            {
                "linked_rsvp": self.name,
                "submitted_by": frappe.session.user,
            },
        )


# nosemgrep: guest-whitelisted-method
@frappe.whitelist(allow_guest=True)
def create_rsvp(fields: str):
    """Create an RSVP submission, filtering input to RSVP_ALLOWED_FIELDS only."""
    fields = json.loads(fields)

    linked_rsvp = fields.get("linked_rsvp")
    if not frappe.db.exists(EVENT_RSVP, linked_rsvp):
        frappe.throw(_("Invalid RSVP ID."), frappe.DoesNotExistError)

    event, event_name, chapter = frappe.db.get_value(
        EVENT_RSVP, linked_rsvp, ["event", "event_name", "chapter"]
    )

    safe_fields = {k: v for k, v in fields.items() if k in RSVP_ALLOWED_FIELDS}
    safe_fields.update(
        {
            "doctype": RSVP_RESPONSE,
            "event": event,
            "event_name": event_name,
            "chapter": chapter,
            "submitted_by": (
                frappe.session.user
                if frappe.session.user not in ("Guest", "Administrator")
                else ""
            ),
        }
    )

    doc = frappe.get_doc(safe_fields)
    try:
        doc.insert(ignore_permissions=True)
    except Exception as error:
        if not is_duplicate_response_error(error):
            raise
        frappe.throw(_("You've Already RSVP'd for this event!"), frappe.ValidationError)
    return doc


def is_duplicate_response_error(error) -> bool:
    """True for the unique-index refusal of a second response for the same form and email.

    deny_if_duplicate() catches the ordinary case before the insert; this catches the
    two requests that arrive together, where both pass that check and the database
    index refuses the second one. Frappe raises UniqueValidationError for a duplicate
    entry on newer versions and lets the driver's IntegrityError through on others.
    """
    return isinstance(error, frappe.UniqueValidationError) or "Duplicate entry" in str(error)
