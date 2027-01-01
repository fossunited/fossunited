from collections import defaultdict

import frappe
from frappe import _
from frappe.query_builder.functions import Count
from frappe.utils import add_days, getdate, now_datetime

from fossunited.doctype_ids import EVENT_CHECKIN, EVENT_TICKET
from fossunited.utils.decorators import require_chapter_or_event_member

ATTENDEE_FIELDS = [
    "name",
    "full_name",
    "designation",
    "organization",
    "wants_tshirt",
    "tier",
    "tshirt_delivered",
    "tshirt_size",
]


@frappe.whitelist()
@require_chapter_or_event_member(event_id="event_id")
def get_attendee_with_checkin_data(event_id: str, filters: dict | None = None) -> dict:
    """
    Get the attendees of the event with their checkin details

    Args:
        event_id (str): The event id
        user (str): The user who is requesting the data

    Returns:
        dict: The attendees of the event with their checkin details
    """
    ALLOWED_FILTER_KEYS = {
        "name",
        "full_name",
        "designation",
        "organization",
        "tier",
        "tshirt_size",
    }
    _filters = {"event": event_id}
    if filters:
        for key, value in filters.items():
            if key in ALLOWED_FILTER_KEYS:
                _filters[key] = ["like", f"%{value}%"]

    return add_checkin_data(frappe.db.get_all(EVENT_TICKET, _filters, ATTENDEE_FIELDS))


@frappe.whitelist()
@require_chapter_or_event_member(event_id="event_id")
def search_attendees(
    event_id: str,
    search: str = "",
    status: str = "",
    tier: str = "",
    after_name: str = "",
    after: str = "",
    limit: int = 20,
) -> dict:
    """
    Search the attendees of an event, sorted by name, one page at a time.

    Args:
        event_id (str): The event id
        search (str): Words to find in the attendee's name or ticket ID, in any order
        status (str): "not_checked_in" or "checked_in" (both for today), or "tshirt_pending"
        tier (str): Only attendees with this ticket tier
        after_name (str): Name of the last attendee already loaded, to get the next page
        after (str): Ticket ID of that attendee
        limit (int): Attendees per page, at most 100

    Returns:
        dict: "attendees", as in get_attendee_with_checkin_data, and the "total" matching
    """
    Ticket = frappe.qb.DocType(EVENT_TICKET)
    query = frappe.qb.from_(Ticket).where(Ticket.event == event_id)

    for word in search.split():
        pattern = f"%{escape_like(word)}%"
        query = query.where(Ticket.full_name.like(pattern) | Ticket.name.like(pattern))

    if tier:
        query = query.where(Ticket.tier == tier)

    if status == "tshirt_pending":
        query = query.where((Ticket.wants_tshirt == 1) & (Ticket.tshirt_delivered == 0))
    elif status in ("checked_in", "not_checked_in"):
        CheckIn = frappe.qb.DocType(EVENT_CHECKIN)
        checked_in_today = (
            frappe.qb.from_(CheckIn)
            .select(CheckIn.parent)
            .where(CheckIn.parenttype == EVENT_TICKET)
            .where(CheckIn.parentfield == "check_ins")
            .where(CheckIn.check_in_time >= getdate())
            .where(CheckIn.check_in_time < add_days(getdate(), 1))
        )
        condition = Ticket.name.isin(checked_in_today)
        query = query.where(condition if status == "checked_in" else condition.negate())

    total = query.select(Count(Ticket.name)).run()[0][0]

    # Continue from the last loaded attendee instead of an offset: checking people in
    # shortens a filtered list, so an offset would skip some of them.
    if after:
        query = query.where(
            (Ticket.full_name > after_name)
            | ((Ticket.full_name == after_name) & (Ticket.name > after))
        )

    attendees = (
        query.select(*[Ticket[field] for field in ATTENDEE_FIELDS])
        .orderby(Ticket.full_name, Ticket.name)
        .limit(min(max(limit, 1), 100))
        .run(as_dict=True)
    )
    return {"attendees": add_checkin_data(attendees), "total": total}


def escape_like(text: str) -> str:
    """Escape LIKE wildcards, so they are searched for as plain text."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@frappe.whitelist()
@require_chapter_or_event_member(event_id="event_id")
def get_attendee_by_ticket(event_id: str, ticket_id: str) -> dict | None:
    """Get one attendee of the event by their exact ticket ID, or None if there is none."""
    attendee = frappe.db.get_value(
        EVENT_TICKET, {"name": ticket_id, "event": event_id}, ATTENDEE_FIELDS, as_dict=True
    )
    return add_checkin_data([attendee])[0] if attendee else None


@frappe.whitelist()
@require_chapter_or_event_member(event_id="event_id")
def get_attendee_tiers(event_id: str) -> list[str]:
    """Get the ticket tiers that the event's attendees have, including free passes."""
    return frappe.get_all(
        EVENT_TICKET,
        filters={"event": event_id, "tier": ["is", "set"]},
        pluck="tier",
        distinct=True,
        order_by="tier asc",
    )


def add_checkin_data(tickets: list[dict]) -> list[dict]:
    """Add each ticket's check-ins to it as `checkin_data`."""
    checkins = get_checkins_by_ticket([ticket["name"] for ticket in tickets])
    for ticket in tickets:
        ticket["checkin_data"] = checkins.get(ticket["name"], [])

    return tickets


def get_checkins_by_ticket(ticket_ids: list[str]) -> dict[str, list[dict]]:
    """Get the check-ins of all given tickets in one query, oldest first, keyed by ticket."""
    if not ticket_ids:
        return {}

    rows = frappe.db.get_all(
        EVENT_CHECKIN,
        {"parent": ["in", ticket_ids], "parenttype": EVENT_TICKET, "parentfield": "check_ins"},
        ["parent", "check_in_time", "checked_in_by"],
        order_by="idx asc",
    )

    users = {row.checked_in_by for row in rows if row.checked_in_by}
    names = {}
    if users:
        names = dict(
            frappe.db.get_all("User", {"name": ["in", users]}, ["name", "full_name"], as_list=True)
        )

    checkins = defaultdict(list)
    for row in rows:
        checkins[row.parent].append(
            {
                "check_in_time": row.check_in_time,
                "checked_in_by": names.get(row.checked_in_by) or row.checked_in_by,
            }
        )
    return checkins


def _get_event_ticket(event_id: str, ticket_id: str):
    # Locked, so two volunteers acting on the same ticket are handled one after the other
    ticket = frappe.get_doc(EVENT_TICKET, ticket_id, for_update=True)
    if ticket.event != event_id:
        frappe.throw(_("Ticket does not belong to this event"), frappe.PermissionError)
    return ticket


def _give_tshirt(ticket):
    if not ticket.wants_tshirt:
        frappe.throw(_("This ticket does not include a T-shirt"), frappe.ValidationError)
    if ticket.tshirt_delivered:
        frappe.throw(_("T-shirt was already given to this attendee"), frappe.ValidationError)
    ticket.tshirt_delivered = True


def _get_attendee(ticket) -> dict:
    attendee = frappe._dict({field: ticket.get(field) for field in ATTENDEE_FIELDS})
    return add_checkin_data([attendee])[0]


@frappe.whitelist()
@require_chapter_or_event_member(event_id="event_id")
def checkin_attendee(event_id: str, attendee: dict, assign_tshirt: bool = False) -> dict:
    """
    Check-in the attendee for the event.

    Args:
        event_id (str): The event ID
        attendee (dict): The attendee details / ticket details
        assign_tshirt (bool): Whether to assign a T-shirt to the attendee

    Returns:
        dict: The updated attendee, as in get_attendee_with_checkin_data
    """
    ticket = _get_event_ticket(event_id, attendee["name"])

    if has_checked_in_today(ticket):
        if assign_tshirt and ticket.get("wants_tshirt") and not ticket.get("tshirt_delivered"):
            # Only update tshirt_delivered, do not add another check-in
            ticket.tshirt_delivered = True
            ticket.save(ignore_permissions=True)
            return _get_attendee(ticket)
        else:
            frappe.throw(_("Attendee is already checked in"), frappe.ValidationError)

    # Perform full check-in
    ticket.append("check_ins", new_checkin())
    if assign_tshirt:
        _give_tshirt(ticket)
    ticket.save(ignore_permissions=True)
    return _get_attendee(ticket)


@frappe.whitelist()
@require_chapter_or_event_member(event_id="event_id")
def undo_attendee_checkin(event_id: str, attendee: dict) -> dict:
    """
    Undo today's check-in for the attendee

    Args:
        attendee (dict): The attendee details / ticket details

    Returns:
        dict: The updated attendee, as in get_attendee_with_checkin_data
    """
    ticket = _get_event_ticket(event_id, attendee["name"])
    remove_today_checkin(ticket, ignore_permissions=True)
    return _get_attendee(ticket)


@frappe.whitelist()
@require_chapter_or_event_member(event_id="event_id")
def assign_tshirt(event_id: str, attendee: dict) -> dict:
    """
    Assign Tshirt to the attendee

    Args:
        event_id (str): The event id
        attendee (dict): The attendee details / ticket details

    Returns:
        dict: The updated attendee, as in get_attendee_with_checkin_data
    """
    ticket = _get_event_ticket(event_id, attendee["name"])
    _give_tshirt(ticket)
    ticket.save(ignore_permissions=True)
    return _get_attendee(ticket)


# for event checkins
def new_checkin() -> dict:
    return {"check_in_time": now_datetime(), "checked_in_by": frappe.session.user}


def has_checked_in_today(doc):
    """Check if document has a check-in today"""
    today = getdate()
    for check_in in doc.check_ins:
        if getdate(check_in.check_in_time) == today:
            return True
    return False


def add_checkin(doc):
    """Add a check-in to document"""
    if has_checked_in_today(doc):
        frappe.throw(_("Already checked in today"))
    doc.append("check_ins", new_checkin())
    doc.save()


def remove_today_checkin(doc, ignore_permissions=False):
    """Remove today's check-in from document"""
    today = getdate()
    for check_in in reversed(doc.check_ins):
        if getdate(check_in.check_in_time) == today:
            doc.remove(check_in)
            doc.save(ignore_permissions=ignore_permissions)
            return True
    frappe.throw(_("No check-in found for today"))
