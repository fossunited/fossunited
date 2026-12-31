// The campaign field that holds the message, for each content type
export const MESSAGE_FIELDS = {
  'Rich Text': 'message',
  Markdown: 'message_md',
  HTML: 'message_html',
}

// Email Group rows from get_email_groups: the fixed, auto-created groups
// (Event Participants, CFP Proposers, ...) use group_type as their display
// name; organiser-made custom groups are all group_type "Other", so their
// own title is the only readable label for those.
export const getEmailGroupLabel = (item) => {
  let label = item.group_type === 'Other' ? item.title : item.group_type

  // For localhost groups, extract status from title
  if (item.name && item.name.endsWith('-Localhost')) {
    const name = item.name.replace(/-[^-]+-Localhost$/, '')
    label = `${name} Participants`
  }

  return label
}

export const validateCampaignFields = (data) => {
  let errors = []

  if (!data.email_group.length) {
    errors.push('Select at least one email group for recipients.')
  }

  if (!data.subject) {
    errors.push('Subject is required.')
  }

  if (!data[MESSAGE_FIELDS[data.content_type] || 'message']?.trim()) {
    errors.push('Message is required.')
  }

  if (data.schedule_sending && !data.schedule_send) {
    errors.push('Schedule time is required')
  }

  return errors
}
