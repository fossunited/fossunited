import frappe
from frappe.tests.utils import FrappeTestCase

from fossunited.api.chapter import check_if_chapter_or_event_core_member
from fossunited.api.checkins import assign_tshirt, checkin_attendee, undo_attendee_checkin
from fossunited.doctype_ids import CHAPTER, EVENT, EVENT_TICKET
from fossunited.tests.factories import (
    FOSSChapterEventFactory,
    FOSSChapterFactory,
    FOSSEventTicketFactory,
    UserFactory,
    get_foss_profile_id,
)


class TestCheckinAuthorization(FrappeTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        self.member = UserFactory.create("with_foss_website_user_role")
        self.chapter = FOSSChapterFactory.create()
        self.chapter.append(
            "chapter_members",
            {
                "chapter_member": get_foss_profile_id(self.member.name),
                "role": "Core Team Member",
            },
        )
        self.chapter.save()
        self.other_chapter = FOSSChapterFactory.create()

        self.event = FOSSChapterEventFactory.create("with_paid_tickets", chapter=self.chapter.name)
        self.other_event = FOSSChapterEventFactory.create(
            "with_paid_tickets", chapter=self.other_chapter.name
        )

    def tearDown(self):
        frappe.set_user("Administrator")

        for event in (self.event, self.other_event):
            for ticket in frappe.get_all(EVENT_TICKET, filters={"event": event.name}):
                frappe.delete_doc(EVENT_TICKET, ticket.name, force=True)
            frappe.delete_doc(EVENT, event.name, force=True)

        for chapter in (self.chapter, self.other_chapter):
            frappe.delete_doc(CHAPTER, chapter.name, force=True)

        frappe.delete_doc("User", self.member.name, force=True)

    def _ticket(self, event, checked_in=False):
        traits = ("with_tshirt", "checked_in") if checked_in else ("with_tshirt",)
        ticket = FOSSEventTicketFactory.create(*traits, event=event.name)

        frappe.set_user(self.member.name)

        self.assertTrue(check_if_chapter_or_event_core_member(self.event.name))
        self.assertFalse(check_if_chapter_or_event_core_member(self.other_event.name))

        return ticket

    def test_cross_event_checkin(self):
        ticket = self._ticket(self.other_event)

        with self.assertRaises(frappe.PermissionError):
            checkin_attendee(self.event.name, {"name": ticket.name}, assign_tshirt=True)

        ticket.reload()
        self.assertFalse(ticket.check_ins)
        self.assertFalse(ticket.tshirt_delivered)

    def test_cross_event_repeat_checkin(self):
        ticket = self._ticket(self.other_event, checked_in=True)

        with self.assertRaises(frappe.PermissionError):
            checkin_attendee(self.event.name, {"name": ticket.name}, assign_tshirt=True)

        ticket.reload()
        self.assertEqual(len(ticket.check_ins), 1)
        self.assertFalse(ticket.tshirt_delivered)

    def test_cross_event_undo_checkin(self):
        ticket = self._ticket(self.other_event, checked_in=True)

        with self.assertRaises(frappe.PermissionError):
            undo_attendee_checkin(self.event.name, {"name": ticket.name})

        ticket.reload()
        self.assertEqual(len(ticket.check_ins), 1)

    def test_cross_event_tshirt_assignment(self):
        ticket = self._ticket(self.other_event)

        with self.assertRaises(frappe.PermissionError):
            assign_tshirt(self.event.name, {"name": ticket.name})

        ticket.reload()
        self.assertFalse(ticket.tshirt_delivered)

    def test_same_event_checkin(self):
        ticket = self._ticket(self.event)

        checkin_attendee(self.event.name, {"name": ticket.name}, assign_tshirt=True)

        ticket.reload()
        self.assertEqual(len(ticket.check_ins), 1)
        self.assertTrue(ticket.tshirt_delivered)

    def test_same_event_repeat_checkin(self):
        ticket = self._ticket(self.event, checked_in=True)

        checkin_attendee(self.event.name, {"name": ticket.name}, assign_tshirt=True)

        ticket.reload()
        self.assertEqual(len(ticket.check_ins), 1)
        self.assertTrue(ticket.tshirt_delivered)

    def test_same_event_undo_checkin(self):
        ticket = self._ticket(self.event, checked_in=True)

        undo_attendee_checkin(self.event.name, {"name": ticket.name})

        ticket.reload()
        self.assertFalse(ticket.check_ins)

    def test_same_event_tshirt_assignment(self):
        ticket = self._ticket(self.event)

        assign_tshirt(self.event.name, {"name": ticket.name})

        ticket.reload()
        self.assertTrue(ticket.tshirt_delivered)
