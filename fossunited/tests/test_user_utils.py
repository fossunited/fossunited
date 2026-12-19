from unittest.mock import MagicMock, patch

from frappe.tests.utils import FrappeTestCase

from fossunited.fossunited.user_utils import create_profile_on_user_create


class TestCreateProfileOnUserCreate(FrappeTestCase):
    def test_existing_profile_does_not_raise_unbound_local_error(self):
        doc = MagicMock(
            email="existing@example.com",
            name="existing@example.com",
            full_name="Existing User",
            username="existing",
        )
        fake_frappe = MagicMock()
        fake_frappe.db.exists.return_value = True

        with patch("fossunited.fossunited.user_utils.frappe", fake_frappe):
            create_profile_on_user_create(doc, None)

        fake_frappe.get_doc.assert_not_called()
        fake_frappe.db.set_value.assert_not_called()
