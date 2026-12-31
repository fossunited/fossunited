# Copyright (c) 2023, Frappe x FOSSUnited and Contributors
# See license.txt
import frappe
from faker import Faker
from frappe.tests.utils import FrappeTestCase

from fossunited.doctype_ids import RESTRICTED_USERNAME, USER_PROFILE
from fossunited.foss_profiles.doctype.foss_user_profile.foss_user_profile import (
    PrivateProfileError,
)
from fossunited.tests.factories import UserFactory

fake = Faker()


class TestFOSSUserProfile(FrappeTestCase):
    def test_add_profile(self):
        # When a FOSSUnitedProfile is created for the user
        user = UserFactory.create()

        # Then verify that the Profile has been stored as expected
        self.assertTrue(frappe.db.exists(USER_PROFILE, {"user": user.name}))

    def test_new_user_with_existing_profile_does_not_crash(self):
        # The first user gets a profile from the after_insert hook.
        user = UserFactory.create()
        email = user.email
        frappe.delete_doc("User", user.name, force=True)
        self.assertTrue(frappe.db.exists(USER_PROFILE, {"email": email}))

        second_name = None
        try:
            # A second user with the same email finds the profile already there.
            # Before the fix the hook used an unbound profile and frappe.throw()
            # turned the UnboundLocalError into a crash.
            second_user = UserFactory.create(email=email)
            second_name = second_user.name
            self.assertTrue(second_name)
            self.assertTrue(frappe.db.exists(USER_PROFILE, {"email": email}))
        finally:
            profile = frappe.db.get_value(USER_PROFILE, {"email": email}, "name")
            if profile:
                frappe.delete_doc(USER_PROFILE, profile, force=True)
            for name in {user.name, second_name}:
                if name and frappe.db.exists("User", name):
                    frappe.delete_doc("User", name, force=True)

    def test_private_profile_access(self):
        test_user = UserFactory.create()

        # Given a private profile
        private_profile = frappe.get_doc(USER_PROFILE, {"user": test_user.name})
        frappe.db.set_value(USER_PROFILE, private_profile.name, "is_private", "1")

        with self.set_user("guest@example.com"):
            with self.assertRaises(PrivateProfileError) as context:
                # When accessing the profile not as admin or user
                # then an exception is raised
                private_profile = frappe.get_doc(USER_PROFILE, {"user": test_user.name})
                # Simulate loading the profile
                private_profile.get_context({})

            self.assertTrue("Profile is Private" in str(context.exception))

        frappe.delete_doc(USER_PROFILE, private_profile.name)
        frappe.delete_doc("User", test_user.name)

    def test_profile_route(self):
        # When a user profile is created
        # Then the route for that profile should be of format: u/<username>
        test_user = UserFactory.create()

        profile = frappe.get_doc(USER_PROFILE, {"user": test_user.name})
        profile.username = fake.user_name()
        profile.save(ignore_permissions=True)

        profile.reload()

        self.assertTrue(profile.route == f"u/{profile.username}")

        profile.delete(force=True)
        test_user.delete(force=True)

    def test_share_user_with_self(self):
        with self.set_user("Guest"):
            test_user = frappe.get_doc(
                {
                    "doctype": "User",
                    "email": fake.email(),
                    "first_name": fake.first_name(),
                },
            ).insert(ignore_permissions=True)
            test_user.reload()

            profile_id = frappe.db.get_value(
                USER_PROFILE,
                {"user": test_user.name},
                "name",
            )

            self.assertTrue(
                frappe.db.exists(
                    "DocShare",
                    {
                        "user": test_user.name,
                        "share_doctype": USER_PROFILE,
                        "share_name": profile_id,
                    },
                )
            )

        test_user.delete(force=True)

    def assert_usernames(self, first_name, last_name, expected):
        """Create a user, and check the username of both the User and the profile."""
        user = UserFactory.create(first_name=first_name, last_name=last_name)
        self.assertEqual(frappe.db.get_value("User", user.name, "username"), expected)
        self.assertEqual(
            frappe.db.get_value(USER_PROFILE, {"user": user.name}, "username"), expected
        )
        return user

    def test_users_with_the_same_name_get_different_usernames(self):
        self.assert_usernames("Zyxwv", "Quux", "zyxwv_quux")
        self.assert_usernames("Zyxwv", "Quux", "zyxwv_quux1")
        self.assert_usernames("Zyxwv", "Quux", "zyxwv_quux2")

    def test_username_of_a_user_without_profile_is_not_reused(self):
        user = self.assert_usernames("Yxwvu", "Quux", "yxwvu_quux")
        frappe.db.delete(USER_PROFILE, {"user": user.name})

        self.assert_usernames("Yxwvu", "Quux", "yxwvu_quux1")

    def test_long_usernames_stay_unique_within_the_limit(self):
        first_name, last_name = "Zyxwvutsrqponm", "Abcdefghijklmnopqrst"

        self.assert_usernames(first_name, last_name, "zyxwvutsrqponm_abcdefghijklmno")
        self.assert_usernames(first_name, last_name, "zyxwvutsrqponm_abcdefghijklmn1")

    def test_single_name_keeps_its_own_username(self):
        # Frappe already saved the username "xwvut" on this same user
        self.assert_usernames("Xwvut", "", "xwvut")

    def test_restricted_usernames_are_skipped(self):
        for username in ("wvuts_quux", "wvuts_quux1"):
            frappe.get_doc({"doctype": RESTRICTED_USERNAME, "username": username}).insert()

        self.assert_usernames("Wvuts", "Quux", "wvuts_quux2")
