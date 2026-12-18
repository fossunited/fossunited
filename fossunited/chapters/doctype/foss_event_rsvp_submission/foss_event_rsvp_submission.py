import json

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, nowdate

from fossunited.api.chapter import (
    check_if_chapter_member,
    check_if_chapter_or_event_core_member,
    get_chapter_members_email,
)
from fossunited.api.checkins import (
    add_checkin,
    has_checked_in_today,
    remove_today_checkin,
)
from fossunited.api.emailing import handle_email_group_subscription
from fossunited.doctype_ids import CHAPTER, EVENT, EVENT_RSVP, RSVP_RESPONSE
from fossunited.foss_profiles.doctype.coc_violation.coc_violation import check_coc

logger = frappe.logger("rsvp_submission", allow_site=True, file_count=50)

RSVP_ALLOWED_FIELDS = {
    "linked_rsvp",
    "name1",
    "email",
    "im_a",
    "subscribe_chapter_mailing",
    "accept_coc",
    "confirm_attendance",
    "custom_answers",
}

# Same submitter-editable set, minus linked_rsvp (which form this even is, not
# theirs to move after the fact) and custom_answers (upserted separately below).
RSVP_UPDATE_ALLOWED_FIELDS = RSVP_ALLOWED_FIELDS - {"linked_rsvp", "custom_answers"}


class FOSSEventRSVPSubmission(Document):
    # begin: auto-generated types
    # This code is auto-generated. Do not modify anything in this block.

    from typing import TYPE_CHECKING

    if TYPE_CHECKING:
        from frappe.types import DF

        from fossunited.fossunited.doctype.event_check_in.event_check_in import (
            EventCheckIn,
        )
        from fossunited.fossunited.doctype.foss_custom_answer.foss_custom_answer import (
            FOSSCustomAnswer,
        )

        accept_coc: DF.Check
        chapter: DF.Data | None
        check_ins: DF.Table[EventCheckIn]
        confirm_attendance: DF.Check
        custom_answers: DF.Table[FOSSCustomAnswer]
        email: DF.Data
        event: DF.Data
        event_name: DF.Data | None
        im_a: DF.Literal["", "Student", "Professional", "FOSS Enthusiast", "Other"]
        linked_rsvp: DF.Link
        name1: DF.Data
        status: DF.Literal["Pending", "Accepted", "Rejected"]
        submitted_by: DF.Link | None
        subscribe_chapter_mailing: DF.Check
    # end: auto-generated types

    def validate(self):
        self.validate_linked_rsvp_exists()

    def before_insert(self):
        self.deny_if_duplicate()
        self.validate_rsvp_is_published()
        self.validate_rsvp_not_closed()
        self.validate_rsvp_not_full()
        self.check_coc_violation()
        self.handle_submission_status()

    def after_insert(self):
        self.close_rsvp_on_max_count()
        self.handle_add_to_email_group()

    def before_save(self):
        if (
            self.has_value_changed("subscribe_chapter_mailing")
            or self.has_value_changed("status")
            or self.has_value_changed("confirm_attendance")
        ):
            self.handle_add_to_email_group()

    def on_trash(self):
        # Remove from both event and chapter groups on delete
        try:
            if self.email:
                handle_email_group_subscription(
                    emails=[self.email],
                    chapter=self.chapter,
                    event=self.event,
                    subscribe_to_chapter=False,
                    subscribe_to_event=False,
                    document_type_event=EVENT,
                )
        except frappe.ValidationError as e:
            frappe.log_error(frappe.get_traceback(), f"on_trash unsubscribe failed: {e}")

    def validate_linked_rsvp_exists(self):
        if not frappe.db.exists(EVENT_RSVP, self.linked_rsvp):
            frappe.throw(_("Invalid RSVP"), frappe.DoesNotExistError)

    def deny_if_duplicate(self):
        already_rsvp = frappe.db.exists(
            RSVP_RESPONSE,
            {"linked_rsvp": self.linked_rsvp, "email": self.email},
        )

        if already_rsvp:
            frappe.throw(_("You've Already RSVP'd for this event!"))

    def validate_rsvp_is_published(self):
        is_system_user = frappe.get_roles(frappe.session.user).count("System Manager")
        is_chapter_member = check_if_chapter_member(chapter=self.chapter, user=frappe.session.user)

        # If the user is system user or team member,
        # don't check for validation before rsvp submission creation
        if is_system_user or is_chapter_member:
            return

        rsvp_published = frappe.db.get_value(EVENT_RSVP, self.linked_rsvp, "is_published")
        if not rsvp_published:
            frappe.throw(_("RSVP is not published"))

    def validate_rsvp_not_full(self):
        rsvp = frappe.get_doc(EVENT_RSVP, self.linked_rsvp)
        if rsvp.is_full():
            frappe.throw(_("RSVP is full. Registration is closed."), frappe.ValidationError)

    def validate_rsvp_not_closed(self):
        rsvp = frappe.get_doc(EVENT_RSVP, self.linked_rsvp)
        event_end_date = frappe.db.get_value(EVENT, self.event, "event_end_date")
        if rsvp.is_rsvp_closed(event_end_date):
            frappe.throw(
                _("RSVP is closed. Registration is no longer accepted."), frappe.ValidationError
            )

    def check_coc_violation(self):
        # A logged-in user may RSVP with another email, so check both.
        emails = [self.email]
        if frappe.session.user != "Guest":
            emails.append(frappe.session.user)
        check_coc(emails, f"RSVP for {self.event_name}", scope=RSVP_RESPONSE)

    def close_rsvp_on_max_count(self):
        rsvp = frappe.get_doc(EVENT_RSVP, self.linked_rsvp)
        if rsvp.is_full():
            self.notify_organizers()

    def notify_organizers(self):
        # Notify the organizers that the RSVP has reached its maximum count
        # This can be done via email or any other notification system
        organizer_email = frappe.db.get_value(
            CHAPTER,
            filters={"name": self.chapter},
            fieldname="email",
        )
        if not organizer_email:
            return

        team_emails = get_chapter_members_email(self.chapter)
        message = f"""
        Dear Organizers,
        <br><br>
        The RSVP for '<strong>{self.event_name}</strong>' has reached its maximum count.<br>
        RSVP form is now closed. Please increase the max count to continue receiving RSVP for this event.<br><br>
        Regards,<br>
        FOSS United Team
        """

        frappe.sendmail(
            recipients=[organizer_email],
            cc=team_emails,
            subject="RSVP Maximum Count Reached",
            message=message,
            reference_doctype=self.doctype,
            reference_name=self.name,
        )

    def handle_submission_status(self):
        # If requires_host_approval == True, but the status is accepted at time of creation,
        # Throw a frappe.PermissionError
        requires_host_approval = bool(
            frappe.db.get_value(EVENT_RSVP, self.linked_rsvp, "requires_host_approval")
        )

        if requires_host_approval and self.status == "Accepted":
            frappe.throw(
                _("Invalid action. Status cannot be `Accepted`."),
                frappe.PermissionError,
            )

        # If the RSVP requires host approval, set the status to Pending
        if requires_host_approval:
            self.status = "Pending"
            return

        # If the RSVP does not require host approval, set the status to Accepted
        self.status = "Accepted"

    def handle_add_to_email_group(self):
        is_accepted = self.status == "Accepted"
        if not self.email:
            return

        handle_email_group_subscription(
            emails=[self.email],
            chapter=self.chapter,
            event=self.event,
            subscribe_to_chapter=self.subscribe_chapter_mailing,
            subscribe_to_event=is_accepted and self.confirm_attendance,
            document_type_event=EVENT,
        )

    @frappe.whitelist()
    def has_checked_in_today(self):
        return has_checked_in_today(self)

    @frappe.whitelist()
    def add_check_in(self):
        """Add a check-in record for this submission"""
        # Check if event allows check-in (between start and end date)
        event_start, event_end = frappe.db.get_value(
            EVENT, self.event, ["event_start_date", "event_end_date"]
        )
        if not self.can_check_in(event_start, event_end):
            frappe.throw(_("Check-in is only available during the event dates"))

        return add_checkin(self)

    @frappe.whitelist()
    def remove_today_check_in(self):
        return remove_today_checkin(self)

    def can_check_in(self, event_start_date, event_end_date):
        """Check if check-in is allowed based on date only (no time)."""
        if not event_start_date or not event_end_date:
            return False

        today = getdate(nowdate())
        start_date = getdate(event_start_date)
        end_date = getdate(event_end_date)

        return start_date <= today <= end_date


@frappe.whitelist()
def self_check_in(submission_name: str):
    """API endpoint for self check-in"""
    if not frappe.session.user or frappe.session.user == "Guest":
        frappe.throw(_("Not permitted"), frappe.PermissionError)

    doc = frappe.get_doc(RSVP_RESPONSE, submission_name)
    if doc.submitted_by != frappe.session.user and not check_if_chapter_or_event_core_member(
        doc.event
    ):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    return doc.add_check_in()


@frappe.whitelist()
def remove_checkin_for_today(submission_name: str):
    """API endpoint to remove today's check-in"""
    if not frappe.session.user or frappe.session.user == "Guest":
        frappe.throw(_("Not permitted"), frappe.PermissionError)

    doc = frappe.get_doc(RSVP_RESPONSE, submission_name)
    if doc.submitted_by != frappe.session.user and not check_if_chapter_or_event_core_member(
        doc.event
    ):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    return doc.remove_today_check_in()


@frappe.whitelist()
def check_if_submitter(submission_name: str) -> bool:
    """Whether the current user submitted, or created, this RSVP."""
    user = frappe.session.user
    if user == "Guest":
        return False

    submitted_by, owner = frappe.db.get_value(
        RSVP_RESPONSE, submission_name, ["submitted_by", "owner"]
    )
    return (submitted_by and submitted_by == user) or (
        owner and owner != "Guest" and owner == user
    )


@frappe.whitelist()
def update_rsvp_submission(submission_name: str, fields: str, custom: str):
    """Update the submitter's own fields and upsert custom answers (update existing, append new)."""
    if not check_if_submitter(submission_name):
        frappe.throw(
            _("You are not authorized to update this submission"),
            frappe.PermissionError,
        )

    fields = json.loads(fields or "{}")
    custom = json.loads(custom or "[]")

    doc = frappe.get_doc(RSVP_RESPONSE, submission_name)

    for k, v in fields.items():
        if k in RSVP_UPDATE_ALLOWED_FIELDS:
            doc.set(k, v)
        else:
            logger.debug(f"Ignored non-editable field: {k}")

    # Build map of existing custom answers (question -> row)
    existing = {row.question: row for row in (doc.custom_answers or [])}

    valid_questions = {
        q.question: q.type for q in frappe.get_doc(EVENT_RSVP, doc.linked_rsvp).custom_questions
    }

    for item in custom:
        q = item.get("question")
        resp = item.get("response")

        if not q:
            continue
        if q not in valid_questions:
            logger.debug(f"Ignored answer to unknown question: {q}")
            continue

        if q in existing:
            existing[q].response = resp
            existing[q].type = valid_questions[q]
        else:
            doc.append(
                "custom_answers",
                {"question": q, "response": resp, "type": valid_questions[q]},
            )

    doc.save()  # runs validations/hooks
    return {"status": "success"}
