import frappe

from fossunited.doctype_ids import EVENT, EVENT_SCHEDULE


def execute():
    """show_schedule now gates the public schedule. Before this, any event with
    schedule rows showed its schedule. Turn the toggle on for those events so
    no schedule that is public today disappears."""
    event_names = frappe.db.get_all(
        EVENT_SCHEDULE,
        filters={"parenttype": EVENT},
        pluck="parent",
        distinct=True,
    )
    if not event_names:
        return
    frappe.db.set_value(
        EVENT,
        {"name": ("in", event_names), "show_schedule": 0},
        "show_schedule",
        1,
        update_modified=False,
    )
