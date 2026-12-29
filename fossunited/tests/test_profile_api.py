import os

import frappe
from frappe.tests.utils import FrappeTestCase

from fossunited.api.profile import MAX_IMAGE_SIZE_BYTES, set_cover_image, set_profile_image
from fossunited.doctype_ids import USER_PROFILE
from fossunited.tests.factories import UserFactory


class TestProfileImageSizeLimit(FrappeTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        self.user = UserFactory.create().name

        filename = f"oversized-{frappe.generate_hash(length=8)}.png"
        self.file_url = f"/files/{filename}"
        self.file_path = frappe.get_site_path("public", "files", filename)
        with open(self.file_path, "wb") as f:
            f.truncate(MAX_IMAGE_SIZE_BYTES + 1)

        frappe.set_user(self.user)

    def tearDown(self):
        frappe.set_user("Administrator")
        os.remove(self.file_path)
        frappe.db.delete(USER_PROFILE, {"user": self.user})
        frappe.delete_doc("User", self.user, force=True)

    def test_oversized_profile_image_error_states_the_real_limit(self):
        with self.assertRaisesRegex(frappe.ValidationError, r"must not exceed 5 MB"):
            set_profile_image(self.file_url)

    def test_oversized_cover_image_error_states_the_real_limit(self):
        with self.assertRaisesRegex(frappe.ValidationError, r"must not exceed 5 MB"):
            set_cover_image(self.file_url)
