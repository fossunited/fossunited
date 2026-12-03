import frappe


def execute():
    """Backfill chapter on existing localhosts from their parent hackathon"""
    frappe.db.sql(
        """
        update `tabFOSS Hackathon LocalHost` l
        join `tabFOSS Hackathon` h on h.name = l.parent_hackathon
        set l.chapter = h.chapter
        where ifnull(l.chapter, '') = ''
        """
    )
