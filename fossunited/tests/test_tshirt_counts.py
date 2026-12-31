import frappe
from frappe.tests.utils import FrappeTestCase

from fossunited.api.tickets import get_tshirt_counts
from fossunited.tests.factories import (
    FOSSChapterEventFactory,
    FOSSChapterFactory,
    FOSSEventTicketFactory,
    UserFactory,
)


class TestTshirtCounts(FrappeTestCase):
    def setUp(self):
        self.organizer = UserFactory.create("with_foss_website_user_role")
        chapter = FOSSChapterFactory.create("with_members", members=[self.organizer.name])
        self.event = FOSSChapterEventFactory.create("with_paid_tickets", chapter=chapter.name)

    def tearDown(self):
        frappe.set_user("Administrator")
        frappe.db.rollback()

    def create_ticket(self, tier, size, delivered=0, event=None):
        ticket = FOSSEventTicketFactory.create(
            "with_tshirt", event=event or self.event.name, tier=tier, tshirt_size=size
        )
        if delivered:
            ticket.db_set("tshirt_delivered", 1)

    def get_counts(self):
        frappe.set_user(self.organizer.name)
        counts = get_tshirt_counts(self.event.name)
        return {(row.tier, row.tshirt_size): (row.total, row.delivered) for row in counts}

    def test_counts_by_tier_and_size(self):
        self.create_ticket("Regular", "M")
        self.create_ticket("Regular", "M", delivered=1)
        self.create_ticket("Regular", "L")
        self.create_ticket("Speaker Free Pass", "M", delivered=1)

        self.assertEqual(
            self.get_counts(),
            {
                ("Regular", "M"): (2, 1),
                ("Regular", "L"): (1, 0),
                ("Speaker Free Pass", "M"): (1, 1),
            },
        )

    def test_tshirts_without_a_size_are_counted(self):
        self.create_ticket("Speaker Free Pass", None)

        self.assertEqual(self.get_counts(), {("Speaker Free Pass", None): (1, 0)})

    def test_tickets_without_a_tshirt_are_not_counted(self):
        FOSSEventTicketFactory.create(event=self.event.name, tier="Regular")

        self.assertEqual(self.get_counts(), {})

    def test_other_events_are_not_counted(self):
        other_event = FOSSChapterEventFactory.create("with_paid_tickets")
        self.create_ticket("Regular", "M", event=other_event.name)

        self.assertEqual(self.get_counts(), {})

    def test_only_organizers_can_see_the_counts(self):
        outsider = UserFactory.create("with_foss_website_user_role")
        frappe.set_user(outsider.name)

        with self.assertRaises(frappe.PermissionError):
            get_tshirt_counts(self.event.name)
