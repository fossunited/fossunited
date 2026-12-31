# Copyright (c) 2024, Frappe x FOSSUnited and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from fossunited.doctype_ids import EVENT, EVENT_TICKET, TICKET_TRANSFER
from fossunited.foss_profiles.doctype.coc_violation.coc_violation import check_coc


class FOSSEventTicketTransfer(Document):
    # begin: auto-generated types
    # This code is auto-generated. Do not modify anything in this block.

    from typing import TYPE_CHECKING

    if TYPE_CHECKING:
        from frappe.types import DF

        approval_token: DF.Data | None
        designation: DF.Data | None
        event: DF.Link | None
        organization: DF.Data | None
        owner_email: DF.Data | None
        owner_name: DF.Data | None
        receiver_email: DF.Data
        receiver_name: DF.Data
        status: DF.Literal["Pending Approval", "Completed", "Cancelled"]
        ticket: DF.Link
        tshirt_size: DF.Data | None
        wants_tshirt: DF.Check
    # end: auto-generated types
    pass

    def before_insert(self):
        self.validate_ticket_exists()
        self.validate_status_is_pending()
        self.validate_non_transferable_free_tier()
        self.check_coc_violation()
        self.approval_token = frappe.generate_hash(length=32)

    def check_coc_violation(self):
        # The sender is not the listed person, so skip the Warn reminder for them.
        event_title = frappe.db.get_value(EVENT, self.event, "event_name")
        check_coc(
            [self.receiver_email],
            f"Ticket transfer for {event_title}",
            scope=TICKET_TRANSFER,
            remind_user=False,
        )

    def before_save(self):
        if self.has_value_changed("status"):
            self.validate_previous_status_is_pending()
            self.validate_status_change_permission()
            if self.status == "Completed":
                self.validate_ticket_exists()
                self.transfer_ticket()

    def validate_previous_status_is_pending(self):
        """
        A transfer can only be resolved once. Without this, a transfer that
        was auto-cancelled as a stale sibling (see close_other_pending_transfers)
        - or one already approved/rejected - could still be flipped again by
        whoever originally had valid owner/receiver credentials for it, even
        though the ticket has since moved on.
        """
        if "System Manager" in frappe.get_roles():
            return
        previous = self.get_doc_before_save()
        if previous and previous.status != "Pending Approval":
            frappe.throw(
                _("This transfer request has already been resolved and can no longer be changed."),
                frappe.ValidationError,
            )

    def validate_status_change_permission(self):
        if "System Manager" in frappe.get_roles():
            return
        # The API already verified the single-use token from the emailed link
        # no need for the caller to also be logged in as owner/receiver.
        if frappe.flags.ticket_transfer_token_verified:
            return
        # Case-insensitive: the ticket's `email` is saved as the attendee
        session_user = (frappe.session.user or "").strip().lower()
        owner_email = (self.owner_email or "").strip().lower()
        receiver_email = (self.receiver_email or "").strip().lower()
        if self.status == "Completed" and session_user != owner_email:
            frappe.throw(
                _(
                    "Only the ticket owner ({0}) can approve this transfer. "
                    "Please log in with that email address, or use the "
                    "Approve link from the transfer email."
                ).format(self.owner_email),
                frappe.PermissionError,
            )
        if self.status == "Cancelled" and session_user not in [
            owner_email,
            receiver_email,
        ]:
            frappe.throw(
                _(
                    "Only {0} or {1} can reject this transfer. Please log in "
                    "with one of those email addresses, or use the Reject "
                    "link from the transfer email."
                ).format(self.owner_email, self.receiver_email),
                frappe.PermissionError,
            )

    def validate(self):
        self.validate_ticket_exists()
        self.validate_non_transferable_free_tier()

    def validate_ticket_exists(self):
        if not frappe.db.exists(EVENT_TICKET, self.ticket):
            frappe.throw(_("Ticket not found"), frappe.DoesNotExistError)

    def validate_status_is_pending(self):
        if self.status != "Pending Approval":
            frappe.throw(
                (
                    "Invalid status change. Status should be 'Pending Approval'. "
                    f"Current status is {self.status}"
                ),
                frappe.ValidationError,
            )

    def transfer_ticket(self):
        try:
            ticket = frappe.get_doc(EVENT_TICKET, self.ticket)
            self.handle_already_transferred_ticket(ticket)
            ticket.full_name = self.receiver_name
            ticket.email = self.receiver_email
            ticket.designation = self.designation
            ticket.organization = self.organization
            ticket.wants_tshirt = self.wants_tshirt
            ticket.tshirt_size = self.tshirt_size
            ticket.is_transfer_ticket = 1
            ticket.save(ignore_permissions=True)
        except Exception as e:
            frappe.throw(str(e), frappe.ValidationError)

        self.close_other_pending_transfers()

    def close_other_pending_transfers(self):
        """
        Once this transfer completes, any other still-pending transfer
        request for the same ticket is stale - its `owner_email` is a
        snapshot from creation time and no longer reflects who actually
        owns the ticket, so leaving it actionable would let an old,
        now-irrelevant request take the ticket away again later. Close
        them silently (no email, no permission re-check - this is a system
        cleanup, not a user action) via a direct bulk update.
        """
        frappe.db.set_value(
            self.doctype,
            {"ticket": self.ticket, "status": "Pending Approval", "name": ["!=", self.name]},
            "status",
            "Cancelled",
        )

    def handle_already_transferred_ticket(self, ticket):
        """
        If the ticket that is to be transferred, is already a transferred ticket,
        then set the `is_transfer_ticket` to 0 (unchecked).

        This is done, so that any notification / doc events associated with change in
        `is_transfer_ticket` field can be triggered again.
        """
        if not ticket.is_transfer_ticket:
            return

        ticket.is_transfer_ticket = 0
        ticket.save(ignore_permissions=True)

    def validate_non_transferable_free_tier(self):
        """Prevent transfer of free tier tickets and enforce event status check."""
        tier = frappe.db.get_value(EVENT_TICKET, self.ticket, "tier")
        if "Free Pass" in tier:
            frappe.throw(_("Free Tier Tickets cannot be transferred!"))

        event_name = frappe.db.get_value(EVENT_TICKET, self.ticket, "event")
        event_status = frappe.db.get_value(EVENT, event_name, "status")

        # avoid scam of people transferring old event tickets
        if event_status != "Live":
            frappe.throw(
                f"Tickets can only be transferred for Live events. Given ticket is for: {event_status} event"
            )
