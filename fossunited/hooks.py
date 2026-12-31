import os as _os

app_name = "fossunited"
app_title = "FOSSUnited Platform"
app_publisher = "Frappe x FOSSUnited"
app_description = "FOSS to organize events and to facilitate the community engagement"
app_email = "developers@fossunited.org"
app_license = "AGPL-3.0"

export_python_type_annotations = True

fixtures = ["State", "City", "FOSS Event Type"]

add_to_apps_screen = [
    {
        "name": app_name,
        "logo": "/assets/fossunited/images/fossu-favicon.png",
        "title": app_title,
        "route": "/app/foss-chapter-event",
    }
]

# Includes in <head>
# ------------------

# include js, css files in header of web template
_css_file = _os.path.join(_os.path.dirname(__file__), "public/css/custom.css")
_css_v = str(int(_os.path.getmtime(_css_file))) if _os.path.exists(_css_file) else "1"
web_include_css = [f"/assets/fossunited/css/custom.css?v={_css_v}"]
web_include_js = ["website.bundle.js"]

required_apps = ["frappe/newsletter", "frappe/blog"]

# Jinja
# -----

# Add all simple route bench rules here
website_route_rules = [
    # Blog Post's DocType route ("blog") would map /blog to the blog app's list page;
    # this rule comes first so /blog renders fossunited/www/blog instead.
    {
        "from_route": "/blog",
        "to_route": "blog",
    },
    {
        "from_route": "/dashboard/<path:app_path>",
        "to_route": "dashboard",
    },
    {
        "from_route": "/<path:event_route>/rsvp/<submission>/edit",
        "to_route": "/rsvp/submission/edit",
    },
    {
        "from_route": "/hack/<permalink>/projects/all",
        "to_route": "/hackathon/projects",
    },
    {
        "from_route": "/hack/<permalink>/host",
        "to_route": "/hackathon/localhosts",
    },
    {
        "from_route": "/c/<chapter>/rss.xml",
        "to_route": "/c/rss.xml",
    },
    {
        "from_route": "/indiafoss/speakers/<slug>",
        "to_route": "indiafoss/speaker_talks",
    },
]

# add methods and filters to jinja environment
jinja = {
    "methods": [
        "fossunited.fossunited.utils.make_badge",
        "fossunited.fossunited.utils.get_doc_likes",
        "fossunited.fossunited.utils.get_request_path",
        "fossunited.fossunited.utils.get_signup_optin_checks",
        "fossunited.fossunited.utils.get_volunteers_data",
        "fossunited.fossunited.utils.get_volunteers_stats",
        "fossunited.fossunited.utils.get_chapter_details",
        "fossunited.stack.utils.get_stack_dict",
        "fossunited.stack.utils.get_inactive_stack",
        "fossunited.www.events.timeline.index.get_must_attend_events",
        "fossunited.fossunited.utils.get_all_city_names",
        # QR as an SVG data URI, for the "Event Ticket" print format
        "frappe.utils.print_format_generator.get_qr_code",
        "fossunited.api.tickets.get_ticket_qr_svg",
    ],
    "filters": [
        "fossunited.fossunited.utils.make_badge",
        "fossunited.fossunited.utils.get_profile_image",
    ],
}


signup_form_template = "fossunited.plugins.show_custom_signup"

# Custom 404 page override
custom_404_page_context = [
    "fossunited.foss_profiles.doctype.foss_user_profile.foss_user_profile.get_404_context",
]

# Document Events
# ---------------
# Hook on document methods and events

doc_events = {
    "User": {
        "after_insert": [
            "fossunited.fossunited.user_utils.set_unique_username",
            "fossunited.fossunited.user_utils.create_profile_on_user_create",
        ],
    },
    "Razorpay Payment": {
        "on_update": [
            "fossunited.ticketing.doctype.foss_event_ticket.foss_event_ticket.handle_payment_on_update"
        ],
        "before_insert": [
            "fossunited.ticketing.doctype.foss_event_ticket.foss_event_ticket.validate_payment_before_insert"
        ],
    },
    "Event Media": {
        "on_update": "fossunited.fossunited.event_media.clear_speakers_cache",
        "on_trash": "fossunited.fossunited.event_media.clear_speakers_cache",
    },
    "FOSS Event CFP Submission": {
        "on_update": "fossunited.fossunited.event_media.clear_speakers_cache",
        "on_trash": "fossunited.fossunited.event_media.clear_speakers_cache",
    },
    "FOSS United Team": {
        "on_update": "fossunited.fossunited.doctype.foss_united_team.foss_united_team.clear_staff_cache",
        "on_trash": "fossunited.fossunited.doctype.foss_united_team.foss_united_team.clear_staff_cache",
    },
    "Newsletter": {
        "autoname": "fossunited.overrides.newsletter_extend.autoname",
    },
    "FOSS Chapter": {
        "validate": "fossunited.fossunited.permissions.validate_child_rows",
        "before_rename": "fossunited.fossunited.permissions.block_rename",
    },
    "FOSS Chapter Event": {
        "validate": [
            "fossunited.fossunited.permissions.validate_child_rows",
            "fossunited.fossunited.permissions.validate_move",
        ],
        "before_rename": "fossunited.fossunited.permissions.block_rename",
    },
    "FOSS Event RSVP": {
        "validate": [
            "fossunited.fossunited.permissions.validate_child_rows",
            "fossunited.fossunited.permissions.validate_move",
        ],
        "before_rename": "fossunited.fossunited.permissions.block_rename",
    },
    "FOSS Event CFP": {
        "validate": [
            "fossunited.fossunited.permissions.validate_child_rows",
            "fossunited.fossunited.permissions.validate_move",
        ],
        "before_rename": "fossunited.fossunited.permissions.block_rename",
    },
}

website_redirects = [
    {"source": "/events/timeline/upcoming", "target": "/events/timeline"},
    {"source": r"c/(.+)/cfp", "target": r"/dashboard/cfp/apply/\1"},
    {"source": r"c/(.+)/cfp/all", "target": r"/dashboard/cfp/all/\1"},
    {"source": r"c/(.+)/schedule", "target": r"/dashboard/schedule/\1"},
    {
        "source": r"c/(.+)/tickets",
        "target": r"/api/method/fossunited.api.pages.buy_tickets_page?route=c/\1",
    },
    # grants pages
    {"source": r"^grants/project(/.*)?$", "target": r"/grants/projects\1"},
    {"source": r"^grants/event(/.*)?$", "target": r"/grants/events\1"},
    {"source": r"^grants/fellowship(/.*)?$", "target": r"/grants/fellowships\1"},
    {"source": r"^grants/grantee(/.*)?$", "target": r"/grants/grantees\1"},
    # rss feeds
    {"source": r"^blog/rss\.xml$", "target": r"/rss.xml"},
    {"source": r"^blog/rss$", "target": r"/rss.xml"},
    {"source": r"^rss$", "target": r"/rss.xml"},
    {"source": r"^(?!.*\.xml$)(.*)/rss$", "target": r"/\1/rss.xml"},
    # blog category pages -> our listing (the blog app's /blog/<category> rule would win otherwise)
    {"source": r"^blog/([^/]+)/?$", "target": r"/blog?category=\1", "redirect_http_status": 302},
    {
        "source": r"hack/(.+)/partner-projects(.*)",
        "target": r"/api/method/fossunited.api.pages.partner_projects_redirect?hack=\1&project=\2",
    },
    # fosshack
    {"source": r"^fosshack/(\d{4})/results/?$", "target": "/fosshack/results?year=\\1"},
]

# Installation
# ----------------
before_install = "fossunited.install.before_install"
after_install = "fossunited.install.after_install"

# Uninstallation
# ----------------
before_uninstall = "fossunited.uninstall.before_uninstall"

extend_doctype_class = {
    "Blog Post": ["fossunited.overrides.blog_post_extend.BlogPostExtend"],
    "Web Form": ["fossunited.overrides.web_form_extend.WebFormExtend"],
}

permission_query_conditions = {
    "FOSS Event CFP Submission": "fossunited.fossunited.permissions.cfp_submission_query",
    "FOSS Event RSVP Submission": "fossunited.fossunited.permissions.rsvp_submission_query",
}

has_permission = {
    "FOSS Chapter": "fossunited.fossunited.permissions.chapter_has_permission",
    "FOSS Chapter Event": "fossunited.fossunited.permissions.event_has_permission",
    "FOSS Event RSVP": "fossunited.fossunited.permissions.event_form_has_permission",
    "FOSS Event CFP": "fossunited.fossunited.permissions.event_form_has_permission",
}

before_tests = "fossunited.setup.before_tests"

# Migration
# ----------------
before_migrate = "fossunited.migrate.before_migrate"
after_migrate = "fossunited.scheduled_tasks.sync_forklore_maintainers"

# Scheduler Events
# ----------------
scheduler_events = {
    "daily_long": [
        "fossunited.scheduled_tasks.conclude_events",
    ],
    "monthly": [
        "fossunited.scheduled_tasks.update_past_job_status",
        "fossunited.scheduled_tasks.sync_forklore_maintainers",
    ],
}
