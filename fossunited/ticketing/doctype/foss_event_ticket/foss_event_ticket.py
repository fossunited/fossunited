# Copyright (c) 2024, Frappe x FOSSUnited and contributors
# For license information, please see license.txt

from collections import Counter
from datetime import datetime
from typing import TYPE_CHECKING

import frappe
from frappe import _
from frappe.model.document import Document

from fossunited.api.emailing import handle_email_group_subscription
from fossunited.doctype_ids import EVENT, EVENT_TICKET, TICKET_TIER
from fossunited.foss_profiles.doctype.coc_violation.coc_violation import check_coc

if TYPE_CHECKING:
    from fossunited.payments.doctype.razorpay_payment.razorpay_payment import (
        RazorpayPayment,
    )


class FOSSEventTicket(Document):
    # begin: auto-generated types
    # This code is auto-generated. Do not modify anything in this block.

    from typing import TYPE_CHECKING

    if TYPE_CHECKING:
        from frappe.types import DF

        from fossunited.fossunited.doctype.event_check_in.event_check_in import (
            EventCheckIn,
        )
        from fossunited.ticketing.doctype.foss_ticket_custom_field.foss_ticket_custom_field import (
            FOSSTicketCustomField,
        )

        accept_coc: DF.Check
        check_ins: DF.Table[EventCheckIn]
        custom_fields: DF.Table[FOSSTicketCustomField]
        customer: DF.Data | None
        designation: DF.Data | None
        email: DF.Data
        event: DF.Link
        full_name: DF.Data
        is_transfer_ticket: DF.Check
        organization: DF.Data | None
        razorpay_payment: DF.Link | None
        subscribe_chapter_mailing: DF.Check
        tier: DF.Data | None
        tshirt_delivered: DF.Check
        tshirt_size: DF.Data | None
        wants_tshirt: DF.Check
    # end: auto-generated types

    @staticmethod
    def create_tickets_for_payment(payment: "RazorpayPayment"):
        """
        Create tickets for a successful payment.
        Handles both global custom fields (applied to all attendees)
        and individual custom fields (per attendee).
        """
        payment_meta_data: dict = frappe.parse_json(payment.meta_data)
        attendees = payment_meta_data.get("attendees", [])

        # Check if custom fields should be applied to all attendees
        custom_fields_apply_to_all = payment_meta_data.get("custom_fields_apply_to_all", False)
        global_custom_fields = payment_meta_data.get("global_custom_fields", {})

        # Tier details come from this event's own tiers, never from data sent by the browser.
        tiers = {
            name: frappe.db.get_value(
                TICKET_TIER,
                {"name": name, "parent": payment.document_name, "parenttype": EVENT},
                ["title", "tshirt_included"],
                as_dict=True,
            )
            for name in {a.get("ticket_type") for a in attendees}
        }
        if not all(tiers.values()):
            frappe.throw(
                _("A ticket tier does not belong to this event."), TicketTierMismatchError
            )

        for attendee in attendees:
            tier = tiers[attendee.get("ticket_type")]
            wants_tshirt = int(attendee.get("wants_tshirt", 0)) or int(bool(tier.tshirt_included))

            ticket_doc = frappe.get_doc(
                {
                    "doctype": EVENT_TICKET,
                    "razorpay_payment": payment.name,
                    "event": payment.document_name,
                    "full_name": attendee.get("full_name"),
                    "email": attendee.get("email"),
                    "subscribe_chapter_mailing": attendee.get("subscribe_chapter_mailing"),
                    "organization": attendee.get("organization"),
                    "designation": attendee.get("designation"),
                    "wants_tshirt": wants_tshirt,
                    "tshirt_size": attendee.get("tshirt_size") if wants_tshirt else None,
                    "accept_coc": attendee.get("accept_coc", 0),
                    "tier": tier.title,
                    "custom_fields": [],
                }
            )

            # Determine which custom fields to use
            if custom_fields_apply_to_all:
                # Use global custom fields for all attendees
                custom_fields = global_custom_fields
            else:
                # Use individual attendee's custom fields
                custom_fields = attendee.get("custom_fields", {})

            # Add custom fields to ticket
            for k, v in custom_fields.items():
                if k and v:
                    ticket_doc.append(
                        "custom_fields",
                        {"field_name": k, "data": str(v)},
                    )

            ticket_doc.save(ignore_permissions=True)

    def before_insert(self):
        if not self.is_ticket_live():
            frappe.throw(_("Ticket sale are closed for this event!"), frappe.PermissionError)

    def after_insert(self):
        self.check_max_tickets()
        self.handle_add_to_email_group()

    def before_save(self):
        if self.has_value_changed("subscribe_chapter_mailing"):
            self.handle_add_to_email_group()

    def handle_add_to_email_group(self):
        # Check if user should be subscribed
        if not self.email:
            return

        event_doc = frappe.get_doc(EVENT, self.event)
        handle_email_group_subscription(
            emails=[self.email],
            chapter=event_doc.chapter,
            event=self.event,
            subscribe_to_chapter=self.subscribe_chapter_mailing,
            subscribe_to_event=self.subscribe_chapter_mailing,
            document_type_event=EVENT,
        )

    def is_ticket_live(self):
        tickets_status = frappe.db.get_value(
            EVENT,
            {"name": self.event},
            "tickets_status",
        )
        return bool(tickets_status == "Live")

    def check_max_tickets(self):
        event = frappe.get_doc(EVENT, self.event)
        tickets_count = frappe.db.count(
            EVENT_TICKET,
            {"event": self.event, "tier": self.tier},
        )

        for tier in event.tiers:
            if (
                tier.title == self.tier
                and tier.maximum_tickets
                and (tickets_count >= tier.maximum_tickets)
            ):
                event.tiers[tier.idx - 1].enabled = 0
                event.save(ignore_permissions=True)
                return


def handle_payment_on_update(doc: "RazorpayPayment", event: str):
    if not is_foss_event(doc):
        return

    if doc.status == "Captured":
        try:
            frappe.db.get_value(EVENT, doc.document_name, "name", for_update=True)
            if tickets_already_created(doc):
                return
            validate_ticket_fulfillment(doc)
            FOSSEventTicket.create_tickets_for_payment(doc)
        except TicketTierMismatchError as e:
            frappe.log_error(
                title="Ticket Creation Skipped",
                message=f"Payment: {doc.name}\nEvent: {doc.document_name}\nReason: {e}",
            )
        except Exception as e:
            frappe.log_error(
                title="Ticket Creation Failed",
                message=f"Payment: {doc.name}\nEvent: {doc.document_name}\nAmount: {doc.amount}\nError: {e}\nMeta: {doc.meta_data}",
            )
            raise


class TicketTierMismatchError(frappe.ValidationError):
    pass


def validate_attendee_tiers(meta_data: dict):
    """Check that the tickets to be issued are exactly the tickets that were priced.

    The amount, tier and capacity checks use `tier_counts`, while tickets are created from
    `attendees`, so both must describe the same tickets.
    """
    tier_counts = meta_data.get("tier_counts") or {}
    attendees = meta_data.get("attendees")
    if not isinstance(tier_counts, dict) or not isinstance(attendees, list):
        frappe.throw(_("Invalid ticket order."), TicketTierMismatchError)

    try:
        ordered = {name: int(count or 0) for name, count in tier_counts.items()}
    except (TypeError, ValueError):
        frappe.throw(_("Invalid ticket count."), TicketTierMismatchError)
    ordered = {name: count for name, count in ordered.items() if count > 0}
    if not ordered:
        frappe.throw(_("No ticket tiers selected."), TicketTierMismatchError)

    issued = Counter()
    for attendee in attendees:
        ticket_type = attendee.get("ticket_type") if isinstance(attendee, dict) else None
        if not ticket_type or not isinstance(ticket_type, str):
            frappe.throw(_("Every attendee needs a ticket tier."), TicketTierMismatchError)
        issued[ticket_type] += 1

    if dict(issued) != ordered:
        frappe.throw(
            _("Attendee tickets do not match the order - please refresh and try again."),
            TicketTierMismatchError,
        )


def validate_tier_availability(tier, event_name: str, count: int):
    if tier.parent != event_name:
        frappe.throw(_("A tier does not belong to this event."), TicketTierMismatchError)
    if not tier.enabled:
        frappe.throw(
            _("Ticket tier '{0}' is not enabled.").format(tier.title),
            TicketTierMismatchError,
        )
    if tier.valid_till and tier.valid_till < datetime.today().date():
        frappe.throw(
            _("Ticket tier '{0}' has expired.").format(tier.title),
            TicketTierMismatchError,
        )
    existing_count = frappe.db.count(
        EVENT_TICKET,
        filters={"tier": tier.title, "event": event_name},
    )
    if tier.maximum_tickets and (existing_count + count) > tier.maximum_tickets:
        frappe.throw(
            _("Not enough seats in '{0}'. Houseful!").format(tier.title),
            TicketTierMismatchError,
        )


def validate_ticket_fulfillment(doc: "RazorpayPayment"):
    payment_meta_data: dict = frappe.parse_json(doc.meta_data)
    tier_counts: dict = payment_meta_data.get("tier_counts") or {}
    event_name = payment_meta_data.get("event")

    if event_name != doc.document_name:
        frappe.throw(_("Payment event does not match its reference."), TicketTierMismatchError)

    event = frappe.db.get_value(EVENT, event_name, ["name", "tickets_status"], as_dict=True)
    if not event or event.tickets_status != "Live":
        frappe.throw(_("Ticket sales are closed for this event."), TicketTierMismatchError)

    validate_attendee_tiers(payment_meta_data)

    for tier_name, count in tier_counts.items():
        count = int(count or 0)
        if count <= 0:
            continue
        try:
            tier = frappe.get_doc(TICKET_TIER, tier_name)
        except frappe.DoesNotExistError:
            frappe.throw(_("Ticket tier no longer exists."), TicketTierMismatchError)
        validate_tier_availability(tier, event_name, count)


def validate_payment_before_insert(doc: "RazorpayPayment", event: str):
    payment_meta_data: dict = frappe.parse_json(doc.meta_data)
    tier_counts: dict = payment_meta_data.get("tier_counts") or {}
    attendees = payment_meta_data.get("attendees", [])
    event_name = payment_meta_data.get("event")

    if not tier_counts:
        frappe.throw(_("No ticket tiers selected."), TicketTierMismatchError)

    validate_attendee_tiers(payment_meta_data)

    calculated_amount = 0.0
    tshirt_included_by_tier: dict[str, bool] = {}

    for tier_name, count in tier_counts.items():
        count = int(count or 0)
        if count <= 0:
            continue

        price = frappe.db.get_value(TICKET_TIER, tier_name, "price")
        tier_details = frappe.get_doc(TICKET_TIER, tier_name)
        tshirt_included_by_tier[tier_name] = bool(tier_details.tshirt_included)

        validate_tier_availability(tier_details, event_name, count)

        calculated_amount += float(price) * count

    paid_tshirts_available, tshirt_price = frappe.db.get_value(
        EVENT, event_name, ["paid_tshirts_available", "t_shirt_price"]
    )
    if paid_tshirts_available:
        num_tshirts = sum(
            1
            for a in attendees
            if a.get("wants_tshirt")
            and not tshirt_included_by_tier.get(a.get("ticket_type"), False)
        )
        calculated_amount += float(tshirt_price or 0) * num_tshirts

    if abs(calculated_amount - float(doc.amount)) > 1:
        frappe.log_error(
            title="Payment Amount Mismatch",
            message=f"Event: {event_name}\nDoc amount: {doc.amount}\nCalculated: {calculated_amount}\nTier counts: {tier_counts}\nTshirt included by tier: {tshirt_included_by_tier}",
        )
        frappe.throw(
            _("Amount mismatch - please refresh and try again."),
            TicketTierMismatchError,
        )


def check_coc_for_ticket_order(buyer_email: str, meta_data: dict, event: str):
    """Check the buyer, attendees and logged-in account before a Razorpay order exists."""
    emails = [buyer_email, *(attendee.get("email") for attendee in meta_data.get("attendees", []))]
    if frappe.session.user != "Guest":
        emails.append(frappe.session.user)
    event_title = frappe.db.get_value(EVENT, event, "event_name")
    check_coc(emails, f"Tickets for {event_title}", scope=EVENT_TICKET)


def is_foss_event(doc: "RazorpayPayment"):
    return doc.document_type == EVENT


def tickets_already_created(doc: "RazorpayPayment"):
    return frappe.db.exists(EVENT_TICKET, {"razorpay_payment": doc.name})
