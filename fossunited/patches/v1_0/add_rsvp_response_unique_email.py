import frappe

from fossunited.doctype_ids import RSVP_RESPONSE


def execute():
    """One response per form and email, enforced by the database.

    deny_if_duplicate() already refuses a second response in before_insert, but
    create_rsvp() is a guest-accessible endpoint: two requests that arrive together
    both pass that check before either row is written, and both land. A unique index
    is the only thing that holds under concurrency.

    Existing duplicates would make the index creation fail, so collapse them first:
    keep the earliest response for each form and email and remove the rest. Every
    removed row is written to the Error Log with its form, email and name, so nothing
    is dropped silently. Responses with no email are left alone; MySQL lets several
    NULLs share a unique index, so they do not block it.
    """
    duplicates = frappe.db.sql(
        """
        select linked_rsvp, email, min(name) as keep_name, count(*) as responses
        from `tabFOSS Event RSVP Submission`
        where ifnull(email, '') != ''
        group by linked_rsvp, email
        having responses > 1
        """,
        as_dict=True,
    )

    for row in duplicates:
        extra_rows = frappe.get_all(
            RSVP_RESPONSE,
            filters={
                "linked_rsvp": row.linked_rsvp,
                "email": row.email,
                "name": ("!=", row.keep_name),
            },
            pluck="name",
        )
        for name in extra_rows:
            frappe.log_error(
                title="Duplicate RSVP response removed",
                message=(
                    f"Removed duplicate response {name} for form {row.linked_rsvp} "
                    f"and email {row.email}; kept {row.keep_name}. "
                    "Removed by the unique-index patch for duplicate RSVP responses."
                ),
            )
            frappe.db.delete(RSVP_RESPONSE, {"name": name})

    frappe.db.add_unique(
        RSVP_RESPONSE,
        ["linked_rsvp", "email"],
        constraint_name="uniq_event_email_once",
    )
