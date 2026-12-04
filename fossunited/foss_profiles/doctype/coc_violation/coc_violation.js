// Copyright (c) 2026, Frappe x FOSSUnited and contributors
// For license information, please see license.txt

frappe.ui.form.on('CoC Violation', {
  refresh(frm) {
    frm.set_query('applies_to', () => ({
      filters: {
        name: [
          'in',
          [
            'FOSS Event RSVP Submission',
            'FOSS Event CFP Submission',
            'FOSS Event Ticket',
            'Event Free Ticket Applications',
            'Event Free Ticket Code',
            'FOSS Event Ticket Transfer',
          ],
        ],
      },
    }))
  },
})
