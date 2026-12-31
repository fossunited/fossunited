<template>
  <div class="relative flex h-full flex-col justify-between gap-4 pb-4">
    <div class="flex flex-col gap-4">
      <div class="space-y-3">
        <h5 class="text-base-semibold mb-1">Email Group</h5>
        <label class="text-sm text-ink-gray-5">Audience&ast;</label>
        <MultiSelect
          :model-value="emailGroupIds"
          :disabled="data.status == 'Sent'"
          class="-mt-2"
          label="Recipients &ast;"
          :options="emailGroups.data || []"
          placeholder="Select Recipients"
          @update:selected-options="(opts) => (data.email_group = opts)"
        />
      </div>
      <div class="space-y-3">
        <h5 class="text-base-semibold mb-1">Subject</h5>
        <FormControl
          v-model="data.subject"
          :disabled="data.status == 'Sent'"
          label="Subject&ast;"
          type="data"
        />
      </div>
      <div class="space-y-3">
        <h5 class="text-base-semibold mb-1">Content</h5>
        <Select
          :model-value="contentType"
          :disabled="data.status == 'Sent'"
          label="Content Type"
          :options="Object.keys(MESSAGE_FIELDS)"
          @update:model-value="($event) => (data.content_type = $event)"
        />
        <TextEditor
          v-if="contentType == 'Rich Text'"
          :disabled="data.status == 'Sent'"
          class="col-span-2 mt-2"
          label="Message"
          :model-value="data.message"
          @update:model-value="($event) => (data.message = $event)"
        />
        <MarkdownFormControl
          v-else
          :key="contentType"
          v-model="data[MESSAGE_FIELDS[contentType]]"
          :format="contentType === 'HTML' ? 'html' : 'markdown'"
          :disabled="data.status == 'Sent'"
          label="Message&ast;"
          :rows="14"
          :description="contentHints[contentType]"
        />
      </div>
      <div class="space-y-3">
        <h5 class="text-base-semibold mb-1">Attachments</h5>
        <FileUploader
          v-if="data.status !== 'Sent'"
          :file-types="['image/*', '.pdf', '.doc', '.docx']"
          :private="false"
          :validate-file="validateFile"
          @success="handleAttachment"
        >
          <template #default="{ uploading, progress, message, error, openFileSelector }">
            <Button
              :loading="uploading"
              :icon-left="IconPlus"
              label="Add Attachments"
              @click="openFileSelector"
            />
            <div v-if="uploading" class="text-sm">Uploading {{ progress }}%</div>
            <div v-if="message" class="text-sm">{{ message }}</div>
            <div v-if="error" class="text-sm text-ink-red-8">{{ error }}</div>
          </template>
        </FileUploader>
        <div v-if="data.attachments" class="flex flex-col gap-2 py-1">
          <div v-for="item in data.attachments" :key="item">
            <a
              class="flex cursor-pointer items-center gap-2 text-base hover:underline"
              :href="createAbsoluteUrlFromRoute(item.file_url.substring(1))"
              target="_blank"
            >
              <IconFile class="h-4 w-4" />
              {{ item.file_name }}
            </a>
          </div>
        </div>
      </div>
      <div
        v-if="data.schedule_sending"
        class="space-y-3 rounded-4 border border-dashed border-outline-blue-1 bg-surface-blue-1 p-4"
      >
        <h5 class="text-base-semibold mb-1">Scheduled Sending</h5>
        <FormControl
          v-model="data.schedule_sending"
          type="checkbox"
          label="Schedule sending at a later time"
          :disabled="data.status == 'Sent'"
        />
        <FormControl
          v-model="data.schedule_send"
          variant="outline"
          type="datetime-local"
          :disabled="data.status == 'Sent'"
          label="Sent Email At&ast;"
        />
      </div>
    </div>
  </div>
</template>
<script setup>
import { IconPlus, IconFile } from '@tabler/icons-vue'
import { FormControl, FileUploader, createResource, MultiSelect, Select } from 'frappe-ui'
import { computed, watch } from 'vue'

import MarkdownFormControl from '@/components/ui/MarkdownFormControl.vue'
import TextEditor from '@/components/ui/TextEditor.vue'
import { getEmailGroupLabel, MESSAGE_FIELDS } from '@/helpers/emailing'
import { createAbsoluteUrlFromRoute } from '@/helpers/utils'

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

const emailGroups = createResource({
  url: 'fossunited.api.emailing.get_email_groups',
  makeParams() {
    return {
      reference_document: props.event,
      chapter: props.chapter,
      document_type: props.document_type,
    }
  },
  auto: true,
  transform(data) {
    return (data || []).map((item) => ({
      label: getEmailGroupLabel(item),
      value: item.name,
      description: `${item.total_subscribers} subscribers`,
    }))
  },
})

const data = defineModel({
  type: Object,
  required: true,
})

// data.value.email_group (the full option objects) is the source of
// truth, kept in sync via @update:selected-options; emailGroupIds is a
// derived, read-only view for MultiSelect's modelValue.
const emailGroupIds = computed(() => (data.value.email_group || []).map((group) => group.value))

// Campaigns without a content type are sent as rich text
const contentType = computed(() => data.value.content_type || 'Rich Text')

const contentHints = {
  Markdown:
    'Write links as [text](https://example.com). HTML tags are not fully supported here, use the HTML content type for them.',
  HTML: 'Use inline styles. Style and script tags are removed.',
}

const handleAttachment = (file) => {
  data.value.attachments.push(file)
}

watch(
  () => data.value,
  (newData) => {
    if (!newData.schedule_sending && data.value.schedule_send) {
      data.value.schedule_send = ''
    }
  },
  { deep: true },
)

// CreateCampaignDrawer/ManageCampaignDrawer stay mounted across opens, so the
// email-group list fetched once on mount goes stale if a new group is created
// in between. Parents call this on open to pick up anything new.
defineExpose({
  reload: () => emailGroups.reload(),
})

const validateFile = (fileObject) => {
  const validTypes = [
    'image/jpeg',
    'image/svg+xml',
    'image/png',
    'application/pdf',
    'application/msword',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  ]

  const maxSize = 10 * 1024 * 1024 // 5 MB

  if (!validTypes.includes(fileObject.type)) {
    return 'Invalid file type.'
  }
  if (fileObject.size > maxSize) {
    return 'File size exceeds the maximum limit of 10 MB.'
  }
}
</script>
