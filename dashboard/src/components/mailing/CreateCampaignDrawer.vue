<template>
  <Drawer v-model="open" title="Create Email Campaign">
    <div class="h-full space-y-4">
      <p class="-mt-4 text-sm text-ink-gray-5">Create email campaigns to be sent to users.</p>
      <EmailFormTemplate
        ref="emailFormRef"
        :model-value="data"
        :event="event"
        :chapter="chapter"
        :document_type="document_type"
      />
      <div class="sticky bottom-0 z-50 -mb-2 w-full space-y-2 border-t bg-surface-base pt-4">
        <ErrorMessage :message="errorMessages" />
        <Button label="Create" class="w-full" variant="solid" @click="handleCampaignCreate" />
      </div>
    </div>
  </Drawer>
</template>
<script setup>
import { ErrorMessage, createResource } from 'frappe-ui'
import { reactive, ref, watch } from 'vue'
import { toast } from 'vue-sonner'

import Drawer from '@/components/ui/Drawer.vue'
import { validateCampaignFields } from '@/helpers/emailing'

import EmailFormTemplate from './EmailFormTemplate.vue'

const errorMessages = ref('')
const open = defineModel({ type: Boolean })
const emit = defineEmits(['create-campaign'])

const props = defineProps({
  event: {
    type: String,
    default: '',
  },
  chapter: {
    type: String,
    default: '',
  },
  document_type: {
    type: String,
    default: 'FOSS Chapter Event',
  },
})

const emptyData = () => ({
  email_group: [],
  subject: '',
  content_type: 'Rich Text',
  attachments: [],
  message: '',
  message_html: '',
  message_md: '',
})

const data = reactive(emptyData())
const emailFormRef = ref(null)

watch(open, (isOpen) => {
  if (isOpen) {
    Object.assign(data, emptyData())
    errorMessages.value = ''
    emailFormRef.value?.reload()
  }
})

const newsletter = createResource({
  url: 'fossunited.api.emailing.create_newsletter_campaign',
  makeParams() {
    return {
      data: data,
      reference_document: props.event,
      chapter: props.chapter,
      document_type: props.document_type,
    }
  },
  onSuccess() {
    toast.success('Campaign created successfully!')
    emit('create-campaign')
    open.value = false
  },
  onError(err) {
    showError(err, `Error while creating campaign!`)
  },
})

const handleCampaignCreate = () => {
  const errors = validateCampaignFields(data)

  if (errors.length) {
    errorMessages.value = errors.join('\n')
    return
  }

  newsletter.fetch()
}
</script>
