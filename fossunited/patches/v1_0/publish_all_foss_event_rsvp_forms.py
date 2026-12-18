import frappe

from fossunited.doctype_ids import EVENT, EVENT_RSVP


def execute():
    """is_published no longer gates RSVP open/closed state in code -- is_closed
    and deadline do that now. Publish every existing form so none 404 on a
    stale is_published=0 left over from before this change, and carry over
    each form's old unpublished intent as is_closed instead:

    - Event concluded: publish and close (nothing to accept anymore).
    - Event upcoming, was unpublished: publish, but mark closed (preserves the
      "not accepting responses" intent that is_published used to carry).
    - Event upcoming, already published: left as is (still open).
    """
    rows = frappe.db.get_all(
        EVENT_RSVP,
        fields=["name", "is_published", "event"],
    )
    for row in rows:
        event_status = frappe.db.get_value(EVENT, row.event, "status")
        if event_status == "Concluded":
            frappe.db.set_value(EVENT_RSVP, row.name, {"is_published": 1, "is_closed": 1})
        elif not row.is_published:
            frappe.db.set_value(EVENT_RSVP, row.name, {"is_published": 1, "is_closed": 1})
