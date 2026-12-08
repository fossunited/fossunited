# Copyright (c) 2026, Frappe x FOSSUnited and contributors
# For license information, please see license.txt

import re

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import escape_html, get_url_to_form, getdate, today, validate_email_address

from fossunited.doctype_ids import (
    COC_EMAIL,
    COC_VIOLATION,
    EVENT_TICKET,
    FREE_TICKET_APPLY,
    FREE_TICKET_CODE,
    PROPOSAL,
    RSVP_RESPONSE,
    TICKET_TRANSFER,
)

GMAIL_DOMAINS = ("gmail.com", "googlemail.com")
EMAIL_INTERVAL_SECONDS = 24 * 60 * 60
COC_PAGE = "/code-of-conduct"
SCOPE_DOCTYPE = "User Select Document Type"
# Every form check_coc is called from. Kept in sync with the applies_to
# field's dropdown, narrowed in coc_violation.js via set_query.
APPLICABLE_SCOPES = (
    RSVP_RESPONSE,
    PROPOSAL,
    EVENT_TICKET,
    FREE_TICKET_APPLY,
    FREE_TICKET_CODE,
    TICKET_TRANSFER,
)


class CoCViolation(Document):
    # begin: auto-generated types
    # This code is auto-generated. Do not modify anything in this block.

    from typing import TYPE_CHECKING

    if TYPE_CHECKING:
        from frappe.core.doctype.user_group_member.user_group_member import UserGroupMember
        from frappe.core.doctype.user_select_document_type.user_select_document_type import (
            UserSelectDocumentType,
        )
        from frappe.types import DF

        applies_to: DF.TableMultiSelect[UserSelectDocumentType]
        emails: DF.SmallText | None
        full_name: DF.Data
        name: DF.Int | None
        notes: DF.MarkdownEditor | None
        reason: DF.SmallText
        status: DF.Literal["Block", "Warn"]
        users: DF.TableMultiSelect[UserGroupMember]
        valid_till: DF.Date | None
        violation_date: DF.Date
    # end: auto-generated types

    def validate(self):
        emails, patterns = parse_identifiers(self.emails)
        if not emails and not patterns and not self.users:
            frappe.throw(_("Add at least one email, regex or user."))
        for email in emails:
            validate_email_address(email, throw=True)
        for pattern in patterns:
            try:
                re.compile(pattern)
            except re.error as error:
                frappe.throw(_("Invalid regex /{0}/: {1}").format(pattern, str(error)))
        if self.valid_till and getdate(self.valid_till) < getdate(self.violation_date):
            frappe.throw(_("Valid Till cannot be before Violation Date."))
        for row in self.applies_to:
            if row.document_type not in APPLICABLE_SCOPES:
                frappe.throw(
                    _("{0} is not one of the forms this can apply to.").format(row.document_type)
                )


def parse_identifiers(text: str | None) -> tuple[list[str], list[str]]:
    """Split the emails field into (emails, regex patterns).

    One entry per line. A line wrapped in /.../ is one regex. Other lines
    split on commas. Lines that start with # are notes and are skipped.
    """
    emails, patterns = [], []
    for line in (text or "").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if len(line) > 2 and line.startswith("/") and line.endswith("/"):
            patterns.append(line[1:-1])
        else:
            emails.extend(part.strip() for part in line.split(",") if part.strip())
    return emails, patterns


def normalize_email(email: str) -> str:
    """Map email aliases to one form: drop +tags, and dots for Gmail."""
    local, _separator, domain = email.strip().lower().partition("@")
    local = local.split("+", 1)[0]
    if domain in GMAIL_DOMAINS:
        local = local.replace(".", "")
        domain = GMAIL_DOMAINS[0]
    return f"{local}@{domain}"


def find_violations(emails: list[str]) -> list[frappe._dict]:
    """Active CoC Violations matching any of these emails.

    Each match carries matched_email, matched_by, and applies_to
    (empty means every form).
    """
    emails = [email.strip().lower() for email in emails if email]
    violations = frappe.get_all(
        COC_VIOLATION,
        or_filters=[["valid_till", "is", "not set"], ["valid_till", ">=", today()]],
        fields=["name", "full_name", "status", "emails"],
    )
    if not violations:
        return []
    violation_names = [str(v.name) for v in violations]
    linked_users = frappe.get_all(
        "User Group Member",
        filters={"parenttype": COC_VIOLATION, "parent": ["in", violation_names]},
        fields=["parent", "user"],
    )
    scopes = frappe.get_all(
        SCOPE_DOCTYPE,
        filters={"parenttype": COC_VIOLATION, "parent": ["in", violation_names]},
        fields=["parent", "document_type"],
    )

    matches = []
    for violation in violations:
        listed, patterns = parse_identifiers(violation.emails)
        rules = {normalize_email(email): f"{email} (listed email)" for email in listed}
        for row in linked_users:
            if row.parent == str(violation.name):
                rules[normalize_email(row.user)] = f"{row.user} (linked user)"
        hit = first_match(emails, rules, patterns)
        if hit:
            violation.matched_email, violation.matched_by = hit
            violation.applies_to = {
                row.document_type for row in scopes if row.parent == str(violation.name)
            }
            matches.append(violation)
    return matches


def first_match(
    emails: list[str], rules: dict[str, str], patterns: list[str]
) -> tuple[str, str] | None:
    """(email used, rule that caught it) for the first email that hits."""
    for email in emails:
        if normalize_email(email) in rules:
            return email, rules[normalize_email(email)]
        for pattern in patterns:
            if re.search(pattern, email, re.IGNORECASE):
                return email, f"/{pattern}/ (regex)"
    return None


def check_coc(emails: list[str], source: str, scope: str, remind_user: bool = True) -> None:
    """Block or alert on a CoC match. Throws only if applies_to covers `scope`.

    `source` names the form for the alert email. `remind_user=False`
    skips the Warn message, e.g. for a ticket transfer's sender.
    """
    violations = find_violations(emails)
    if not violations:
        return
    for violation in violations:
        # The throw below rolls back this transaction, so alert from a job.
        frappe.enqueue(
            "fossunited.foss_profiles.doctype.coc_violation.coc_violation.notify_team",
            violation_name=violation.name,
            source=source,
            matched_email=violation.matched_email,
            matched_by=violation.matched_by,
        )

    coc_link = f'<a href="{COC_PAGE}">{_("Code of Conduct")}</a>'
    blocks = any(
        v.status == "Block" and (not v.applies_to or scope in v.applies_to) for v in violations
    )
    if blocks:
        frappe.throw(
            _(
                "You cannot complete this action. Please reach out to {0} if you have "
                "questions. Read our {1}."
            ).format(COC_EMAIL, coc_link),
            frappe.ValidationError,
            title=_("Registration blocked"),
        )
    if remind_user and any(v.status == "Warn" for v in violations):
        frappe.msgprint(
            _(
                "You have a warning on record for a Code of Conduct violation. "
                "Please make sure you follow our {0}."
            ).format(coc_link),
            title=_("Code of Conduct reminder"),
            indicator="orange",
        )


def notify_team(violation_name: int, source: str, matched_email: str, matched_by: str) -> None:
    violation = frappe.get_doc(COC_VIOLATION, violation_name)
    # Form input is untrusted; escape it before it lands in HTML.
    lines = [
        _("Form: {0}").format(escape_html(source)),
        _("Email used: {0}").format(escape_html(matched_email)),
        _("Matched by: {0}").format(escape_html(matched_by)),
        _("Status: {0}").format(violation.status),
    ]
    violation.add_comment("Info", "<br>".join(lines))

    # Every attempt is logged above; email at most once a day so spam stays quiet.
    # SET NX claims the slot atomically; give it back if this job rolls back.
    # set_value has no NX, so use raw set with make_key, which adds the site prefix.
    email_sent_key = f"coc_alert_email:{violation.name}"
    # nosemgrep: frappe-cache-breaks-multitenancy
    if not frappe.cache.set(
        frappe.cache.make_key(email_sent_key), 1, nx=True, ex=EMAIL_INTERVAL_SECONDS
    ):
        return
    frappe.db.after_rollback.add(lambda: frappe.cache.delete_value(email_sent_key))

    link = get_url_to_form(COC_VIOLATION, violation.name)
    frappe.sendmail(
        recipients=[COC_EMAIL],
        subject=_("CoC alert: {0} tried to register").format(violation.full_name),
        message="<br>".join(lines) + f'<p><a href="{link}">{_("View CoC Violation")}</a></p>',
        reference_doctype=COC_VIOLATION,
        reference_name=violation.name,
    )
