import re

import frappe
from frappe import _

from fossunited.api.profile import is_valid_username
from fossunited.doctype_ids import DEFAULT_USER_PHOTO, USER_PROFILE

_PROFILE_FIELDS = ["name", "full_name", "profile_photo", "bio", "route", "email"]


def fetch_user_profiles(identifiers, fallback_bio="", force_bio=False):
    """Fetch FOSS User Profiles by email or profile docname. Preserves input order."""
    if not identifiers:
        return []

    emails = [i for i in identifiers if "@" in i]
    names = [i for i in identifiers if "@" not in i]

    found = {}
    if emails:
        for p in frappe.db.get_all(USER_PROFILE, {"email": ["in", emails]}, _PROFILE_FIELDS):
            found[p.email] = p
    if names:
        for p in frappe.db.get_all(USER_PROFILE, {"name": ["in", names]}, _PROFILE_FIELDS):
            found.setdefault(p.name, p)

    result = []
    for identifier in identifiers:
        p = found.get(identifier)
        if p:
            result.append(
                {
                    "full_name": p.full_name,
                    "profile_photo": p.profile_photo or DEFAULT_USER_PHOTO,
                    "bio": fallback_bio if force_bio else (p.bio or fallback_bio),
                    "route": f"/{p.route}" if p.route else "#",
                }
            )
        elif "@" not in identifier:
            # Plain name with no matching profile - show as static card
            result.append(
                {
                    "full_name": identifier,
                    "profile_photo": DEFAULT_USER_PHOTO,
                    "bio": fallback_bio,
                    "route": "#",
                }
            )
    return result


def set_unique_username(doc, method):
    full_name = doc.full_name.lower()
    doc.first_name = full_name.split(" ")[0]
    doc.last_name = " ".join(full_name.split(" ")[1:])
    initial_username = re.sub(r"[^a-z0-9_]", "", full_name.replace(" ", "_"))
    doc.username = generate_username(initial_username, doc.name)


def create_profile_on_user_create(doc, method):
    """
    Automatically Create a FOSS User Profile on User Creation / Signup
    """
    if not frappe.db.exists(
        USER_PROFILE,
        {"email": doc.email},
    ):
        profile = frappe.get_doc(
            {
                "doctype": USER_PROFILE,
                "user": doc.name,
                "full_name": doc.full_name,
                "username": doc.username,
                "is_published": 0,
            }
        )
        profile.insert(ignore_permissions=True)

    try:
        frappe.db.set_value(
            "User", profile.user, "username", profile.username, update_modified=False
        )
    except Exception as e:
        frappe.throw(_(f"Error updating username. Error: {e}"))


def generate_username(username, user=None):
    """
    Generate a Unique Username between 3 and 30 characters

    Usernames are unique for both User and FOSS User Profile, so check both.
    `user` is the User the username is for, its own username is not a clash.
    Restricted usernames are skipped, the profile would reject them.
    """
    base = username.ljust(3, "_")
    username = base[:30]
    count = 0
    while (
        frappe.db.exists(USER_PROFILE, {"username": username})
        or frappe.db.exists("User", {"username": username, "name": ["!=", user or ""]})
        or not is_valid_username(username, "")
    ):
        count += 1
        suffix = str(count)
        username = base[: 30 - len(suffix)] + suffix
    return username
