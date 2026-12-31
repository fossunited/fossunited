// The campaign field that holds the message, for each content type
export const MESSAGE_FIELDS = {
  'Rich Text': 'message',
  Markdown: 'message_md',
  HTML: 'message_html',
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
