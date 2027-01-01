from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import now_datetime

from fossunited.api.chapter import check_if_chapter_or_event_core_member
from fossunited.api.checkins import (
    assign_tshirt,
    checkin_attendee,
    get_attendee_by_ticket,
    get_attendee_tiers,
    get_attendee_with_checkin_data,
    search_attendees,
    undo_attendee_checkin,
)
from fossunited.doctype_ids import CHAPTER, EVENT, EVENT_CHECKIN, EVENT_TICKET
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


class TestAttendeeCheckinList(FrappeTestCase):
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
        self.event = FOSSChapterEventFactory.create("with_paid_tickets", chapter=self.chapter.name)

    def tearDown(self):
        frappe.set_user("Administrator")
        for ticket in frappe.get_all(EVENT_TICKET, filters={"event": self.event.name}):
            frappe.delete_doc(EVENT_TICKET, ticket.name, force=True)
        frappe.delete_doc(EVENT, self.event.name, force=True)
        frappe.delete_doc(CHAPTER, self.chapter.name, force=True)
        frappe.delete_doc("User", self.member.name, force=True)

    def _ticket(self, *check_in_times, **attributes):
        return FOSSEventTicketFactory.create(
            event=self.event.name,
            check_ins=[{"check_in_time": time} for time in check_in_times],
            **attributes,
        ).name

    def _search(self, **params):
        with self.set_user(self.member.name):
            return search_attendees(self.event.name, **params)

    def _found(self, **params):
        return [attendee.full_name for attendee in self._search(**params)["attendees"]]

    def _attendees(self):
        with self.set_user(self.member.name):
            return get_attendee_with_checkin_data(self.event.name)

    def _query_count(self):
        sql = frappe.db.__class__.sql
        with patch.object(frappe.db.__class__, "sql", autospec=True, side_effect=sql) as spy:
            self._attendees()
        return spy.call_count

    def test_query_count_does_not_grow_with_attendees(self):
        self._ticket("2026-01-01 10:00:00")
        self._attendees()  # warm caches
        with_one_attendee = self._query_count()

        for _ in range(3):
            self._ticket("2026-01-01 10:00:00")

        self.assertEqual(self._query_count(), with_one_attendee)

    def test_each_attendee_gets_their_own_checkins_oldest_first(self):
        day_1, day_2 = "2026-01-01 10:00:00", "2026-01-02 10:00:00"
        both_days = self._ticket(day_1, day_2)
        second_day = self._ticket(day_2)
        never = self._ticket()
        # Give the later check-in the later `modified`, so the default sort would return it first
        for row in frappe.get_all(EVENT_CHECKIN, {"parent": both_days}, ["name", "idx"]):
            modified = f"2026-01-0{row.idx} 10:00:00"
            frappe.db.set_value(
                EVENT_CHECKIN, row.name, "modified", modified, update_modified=False
            )

        checkins = {
            attendee.name: [str(row["check_in_time"]) for row in attendee.checkin_data]
            for attendee in self._attendees()
        }

        self.assertEqual(checkins, {both_days: [day_1, day_2], second_day: [day_2], never: []})

    def test_checkin_records_who_did_it(self):
        ticket = self._ticket()
        with self.set_user(self.member.name):
            checkin_attendee(self.event.name, {"name": ticket})

        (row,) = self._attendees()[0].checkin_data
        self.assertEqual(row["checked_in_by"], self.member.full_name)

    def test_checkin_without_recorded_volunteer_has_no_name(self):
        self._ticket("2026-01-01 10:00:00")

        (row,) = self._attendees()[0].checkin_data
        self.assertIsNone(row["checked_in_by"])

    def test_undo_keeps_checkins_from_earlier_days(self):
        ticket = self._ticket("2026-01-01 10:00:00")

        with self.set_user(self.member.name), self.assertRaises(frappe.ValidationError):
            undo_attendee_checkin(self.event.name, {"name": ticket})

        self.assertEqual(len(self._attendees()[0].checkin_data), 1)

    def test_undo_without_checkins_is_rejected(self):
        ticket = self._ticket()

        with self.set_user(self.member.name), self.assertRaises(frappe.ValidationError):
            undo_attendee_checkin(self.event.name, {"name": ticket})

    def test_actions_return_the_updated_attendee(self):
        ticket = {"name": self._ticket(wants_tshirt=1, tshirt_size="M")}

        with self.set_user(self.member.name):
            self.assertEqual(len(checkin_attendee(self.event.name, ticket).checkin_data), 1)
            self.assertTrue(assign_tshirt(self.event.name, ticket).tshirt_delivered)
            self.assertEqual(undo_attendee_checkin(self.event.name, ticket).checkin_data, [])

    def test_event_without_attendees_returns_empty_list(self):
        self.assertEqual(self._attendees(), [])

    def test_search_matches_name_words_in_any_order(self):
        self._ticket(full_name="David Malan")
        self._ticket(full_name="David Warner")

        self.assertEqual(self._found(search="mala dav"), ["David Malan"])

    def test_search_matches_ticket_id(self):
        ticket = self._ticket(full_name="Asha Rao")
        self._ticket(full_name="Bela Rao")

        self.assertEqual(self._found(search=ticket), ["Asha Rao"])

    def test_search_treats_wildcards_as_text(self):
        self._ticket(full_name="Asha Rao")

        self.assertEqual(self._found(search="%"), [])
        self.assertEqual(self._found(search="_"), [])

    def test_search_only_returns_this_events_attendees(self):
        other_event = FOSSChapterEventFactory.create(
            "with_paid_tickets", chapter=self.chapter.name
        )
        other = FOSSEventTicketFactory.create(event=other_event.name)
        self.addCleanup(frappe.delete_doc, EVENT, other_event.name, force=True)
        self.addCleanup(frappe.delete_doc, EVENT_TICKET, other.name, force=True)

        self.assertEqual(self._search(search=other.name), {"attendees": [], "total": 0})

    def test_search_requires_event_membership(self):
        outsider = UserFactory.create("with_foss_website_user_role")
        self.addCleanup(frappe.delete_doc, "User", outsider.name, force=True)

        with self.set_user(outsider.name), self.assertRaises(frappe.PermissionError):
            search_attendees(self.event.name)

    def test_status_filters(self):
        self._ticket(full_name="Never")
        self._ticket("2026-01-01 10:00:00", full_name="Earlier Day")
        self._ticket(now_datetime(), full_name="Today", wants_tshirt=1, tshirt_size="M")

        self.assertEqual(self._found(status="not_checked_in"), ["Earlier Day", "Never"])
        self.assertEqual(self._found(status="checked_in"), ["Today"])
        self.assertEqual(self._found(status="tshirt_pending"), ["Today"])

    def test_tier_filter(self):
        self._ticket(full_name="Asha Rao", tier="General")
        self._ticket(full_name="Bela Rao", tier="Speaker Free Pass")

        self.assertEqual(self._found(tier="Speaker Free Pass"), ["Bela Rao"])
        with self.set_user(self.member.name):
            self.assertEqual(get_attendee_tiers(self.event.name), ["General", "Speaker Free Pass"])

    def test_next_page_skips_nobody_after_a_checkin(self):
        first = self._ticket(full_name="Asha")
        self._ticket(full_name="Bela")
        self._ticket(full_name="Bela")
        self._ticket(full_name="Chitra")

        page = self._search(status="not_checked_in", limit=2)
        self.assertEqual([page["total"], len(page["attendees"])], [4, 2])
        seen = [attendee.name for attendee in page["attendees"]]
        self.assertEqual(seen[0], first)

        with self.set_user(self.member.name):
            for name in seen:
                checkin_attendee(self.event.name, {"name": name})

        rest = self._found(
            status="not_checked_in",
            limit=2,
            after_name=page["attendees"][-1].full_name,
            after=seen[-1],
        )
        self.assertEqual(rest, ["Bela", "Chitra"])

    def test_next_page_skips_nobody_after_the_last_ticket_is_renamed(self):
        last = self._ticket(full_name="Asha")
        self._ticket(full_name="Bela")
        self._ticket(full_name="Chitra")

        self._search(limit=1)
        frappe.db.set_value(EVENT_TICKET, last, "full_name", "Zara")

        rest = self._found(after_name="Asha", after=last)
        self.assertEqual(rest, ["Bela", "Chitra", "Zara"])

    def test_attendee_by_ticket_needs_the_exact_ticket_of_this_event(self):
        ticket = self._ticket(full_name="Asha Rao")
        other_event = FOSSChapterEventFactory.create(
            "with_paid_tickets", chapter=self.chapter.name
        )
        other = FOSSEventTicketFactory.create(event=other_event.name)
        self.addCleanup(frappe.delete_doc, EVENT, other_event.name, force=True)
        self.addCleanup(frappe.delete_doc, EVENT_TICKET, other.name, force=True)

        with self.set_user(self.member.name):
            found = get_attendee_by_ticket(self.event.name, ticket)
            self.assertEqual([found.full_name, found.checkin_data], ["Asha Rao", []])
            self.assertIsNone(get_attendee_by_ticket(self.event.name, ticket[:-1]))
            self.assertIsNone(get_attendee_by_ticket(self.event.name, other.name))

    def test_checkin_does_not_give_a_second_tshirt(self):
        ticket = {"name": self._ticket(wants_tshirt=1, tshirt_size="M")}

        with self.set_user(self.member.name):
            assign_tshirt(self.event.name, ticket)
            with self.assertRaises(frappe.ValidationError):
                checkin_attendee(self.event.name, ticket, assign_tshirt=True)
            attendee = checkin_attendee(self.event.name, ticket)

        self.assertEqual(len(attendee.checkin_data), 1)
        self.assertTrue(attendee.tshirt_delivered)

    def test_tshirt_is_not_given_without_the_addon(self):
        ticket = {"name": self._ticket(wants_tshirt=0)}

        with self.set_user(self.member.name):
            with self.assertRaises(frappe.ValidationError):
                assign_tshirt(self.event.name, ticket)
            with self.assertRaises(frappe.ValidationError):
                checkin_attendee(self.event.name, ticket, assign_tshirt=True)

    def test_tshirt_cannot_be_given_twice(self):
        ticket = {"name": self._ticket(wants_tshirt=1, tshirt_size="M")}

        with self.set_user(self.member.name):
            assign_tshirt(self.event.name, ticket)
            with self.assertRaises(frappe.ValidationError):
                assign_tshirt(self.event.name, ticket)
