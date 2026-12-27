import frappe
from frappe import _
from frappe.query_builder.functions import Count

from fossunited.doctype_ids import (
    CHAPTER,
    EVENT,
    EVENT_CFP,
    PROPOSAL,
    PROPOSAL_REVIEW,
    USER_PROFILE,
)


def has_reviewer_role() -> bool:
    return bool(
        frappe.db.exists(
            "Has Role",
            {"role": "CFP Reviewer", "parent": frappe.session.user},
        )
    )


def get_reviewed_counts(cfps: list[str]) -> dict[str, int]:
    """Return how many reviews the current user has given in each CFP."""
    reviewer_profile = frappe.db.get_value(USER_PROFILE, {"email": frappe.session.user}, "name")

    Review = frappe.qb.DocType(PROPOSAL_REVIEW)
    Proposal = frappe.qb.DocType(PROPOSAL)
    rows = (
        frappe.qb.from_(Review)
        .join(Proposal)
        .on(Review.parent == Proposal.name)
        .select(Proposal.linked_cfp, Count(Review.name))
        .where(Review.parenttype == PROPOSAL)
        .where(Review.reviewer_profile == reviewer_profile)
        .where(Proposal.linked_cfp.isin(cfps))
        .groupby(Proposal.linked_cfp)
    ).run()
    return dict(rows)


@frappe.whitelist()
def get_events_by_open_cfp() -> list:
    """
    Get all the upcoming events with open CFP

    Returns:
        list: List of events with open CFP
    """
    if not has_reviewer_role():
        frappe.throw(_("Unauthorized Access"), frappe.PermissionError)

    events = frappe.get_all(
        EVENT,
        filters={
            "status": "Live",
            "is_published": 1,
            "event_start_date": [">=", frappe.utils.nowdate()],
            "is_external_event": 0,
        },
        fields=[
            "name",
            "chapter",
            "event_name",
            "event_start_date",
            "event_end_date",
        ],
        page_length=99,
        order_by="event_start_date",
    )

    cfps = {}
    for cfp in frappe.get_all(
        EVENT_CFP, {"event": ["in", [event.name for event in events]]}, ["name", "event"]
    ):
        cfps.setdefault(cfp.event, cfp.name)

    if not cfps:
        return []

    cfp_names = list(cfps.values())
    chapters = {
        chapter.name: chapter
        for chapter in frappe.get_all(
            CHAPTER,
            {"name": ["in", [event.chapter for event in events if event.chapter]]},
            ["name", "chapter_name", "chapter_type"],
        )
    }
    submission_counts = {
        row.linked_cfp: row.count
        for row in frappe.get_all(
            PROPOSAL,
            {"linked_cfp": ["in", cfp_names]},
            ["linked_cfp", {"COUNT": "name", "as": "count"}],
            group_by="linked_cfp",
        )
    }
    reviewed_counts = get_reviewed_counts(cfp_names)

    cfps_to_review = []

    for event in events:
        cfp = cfps.get(event.name)
        if not cfp:
            continue

        chapter = chapters.get(event.chapter) or frappe._dict()
        submission_count = submission_counts.get(cfp, 0)
        reviewed_count = reviewed_counts.get(cfp, 0)

        cfps_to_review.append(
            {
                "event": event.name,
                "event_name": event.event_name,
                "start_date": event.event_start_date,
                "end_date": event.event_end_date,
                "cfp": cfp,
                "submission_count": submission_count,
                "reviewed_count": reviewed_count,
                "not_reviewed_count": submission_count - reviewed_count,
                "chapter": chapter.name,
                "chapter_name": chapter.chapter_name,
                "chapter_type": chapter.chapter_type,
            }
        )

    return cfps_to_review
