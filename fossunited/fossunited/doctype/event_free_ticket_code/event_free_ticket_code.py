# Copyright (c) 2025, Frappe x FOSSUnited and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from fossunited.api.chapter import check_if_chapter_or_event_core_member
from fossunited.doctype_ids import EVENT, FREE_TICKET_CODE
from fossunited.foss_profiles.doctype.coc_violation.coc_violation import check_coc


class EventFreeTicketCode(Document):
    # begin: auto-generated types
    # This code is auto-generated. Do not modify anything in this block.

    from typing import TYPE_CHECKING

    if TYPE_CHECKING:
        from frappe.types import DF

        company: DF.Data | None
        event: DF.Link
        full_name: DF.Data | None
        is_used: DF.Check
        mapped_email: DF.Data
        max_count: DF.Int
        other_tier: DF.Data | None
        tier: DF.Literal[
            "Volunteer",
            "Speaker/Workshop Host",
            "Community Partner",
            "Sponsor",
            "Diversity Scholar",
            "Booth Manager",
            "Other",
        ]
        tshirt_included: DF.Check
        used_count: DF.Int
    # end: auto-generated types

    def before_insert(self):
        self.validate_event_eligibility()
        self.check_coc_violation()
        self.warn_duplicate_email()

    def on_trash(self):
        self.permit_only_team()

    def before_save(self):
        self.permit_only_team()
        self.sync_is_used()

    def validate_event_eligibility(self):
        """Only issue free ticket codes for paid events that is Live"""
        event = frappe.db.get_value(
            EVENT, self.event, ["is_paid_event", "event_start_date"], as_dict=True
        )
        if not event:
            frappe.throw(_("Selected event does not exist."))

        if not event.is_paid_event:
            frappe.throw(_("Free ticket codes can only be issued for paid events."))

        if event.event_start_date and event.event_start_date <= frappe.utils.now_datetime():
            frappe.throw(_("Free ticket codes can only be issued for upcoming Live events only."))

    def check_coc_violation(self):
        # Staff-only doctype: this stops a coupon being made (and emailed out) for a
        # banned person, earlier than the redemption check on the application itself.
        if not self.mapped_email:
            return
        event_title = frappe.db.get_value(EVENT, self.event, "event_name")
        check_coc(
            [self.mapped_email], f"Free ticket code for {event_title}", scope=FREE_TICKET_CODE
        )

    def sync_is_used(self):
        """Keep is_used in sync with max_count/used_count."""
        self.is_used = 1 if int(self.used_count or 0) >= int(self.max_count or 0) else 0

    def warn_duplicate_email(self):
        """Non-blocking heads-up in Desk: this email already has a coupon
        for this event. Doesn't stop the save - duplicates are allowed
        (e.g. a deliberate resend via an email alias).
        """
        if not self.mapped_email or not self.event:
            return

        existing = frappe.db.get_value(
            self.doctype,
            {
                "event": self.event,
                "mapped_email": self.mapped_email,
                "name": ["!=", self.name or ""],
            },
            ["name", "tier", "other_tier"],
            as_dict=True,
        )
        if existing:
            tier_label = (
                existing.other_tier
                if existing.tier == "Other" and existing.other_tier
                else existing.tier
            )
            frappe.msgprint(
                _('note: {0} already has a coupon ({1}) under "{2}" for this event.').format(
                    self.mapped_email, existing.name, tier_label
                ),
                indicator="orange",
                alert=True,
            )

    def permit_only_team(self):
        """Allow only event/chapter team members to modify."""

        user = frappe.session.user
        roles = frappe.get_roles(user)

        if "System Manager" in roles or "Administrator" in roles:
            return True

        if check_if_chapter_or_event_core_member(self.event):
            return True

        frappe.log_error(
            title="Permission Denied: Free Ticket Code Modification",
            message=f"User {user} attempted to modify free ticket code for event {self.event}",
        )
        frappe.throw(
            _("You are not allowed to modify free ticket codes for this event."),
            frappe.PermissionError,
        )
