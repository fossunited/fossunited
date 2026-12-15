<template>
  <div v-if="cfp_form.data && cfp.doc" class="flex flex-col gap-8 px-4 py-8 md:p-8">
    <MessageBanner
      v-if="showReopenNudge"
      variant="warning"
      message="Deadline is in the future, but the form is still Closed. Click Publish Form to accept submissions again."
    />
    <div class="flex flex-row justify-end gap-2">
      <Button
        class="w-fit"
        size="md"
        :theme="cfp.doc.status == 'Live' ? 'red' : 'green'"
        :icon-left="cfp.doc.status == 'Live' ? IconCancel : IconUpload"
        :label="cfp.doc.status == 'Live' ? 'Unpublish Form' : 'Publish Form'"
        :disabled="cfp.setValue.loading"
        @click="togglePublishForm"
      />
      <Button size="md" variant="solid" label="Save Changes" @click="updateCfpForm" />
    </div>
    <div>
      <div class="grid gap-x-8 gap-y-6 sm:grid-cols-1 md:grid-cols-2">
        <div class="flex flex-col gap-2 text-base">
          <span>Route of the CFP form</span>
          <CopyToClipboardComponent :route="getCfpRoute" />
        </div>
      </div>
    </div>
    <div class="my-4 flex flex-col gap-6">
      <div class="border-b-2 pb-2 font-semibold text-ink-gray-8">Edit Details</div>
      <div class="grid gap-x-8 gap-y-8 sm:grid-cols-1 md:grid-cols-2">
        <div class="flex flex-col gap-2">
          <FormControl
            v-model="cfp.doc.allow_cfp_edit"
            type="checkbox"
            label="Allow Proposal Edit"
            size="md"
          />
          <span class="text-sm text-ink-gray-5"
            >Allow users to edit their CFP after submission.</span
          >
        </div>
        <div class="flex flex-col gap-2">
          <FormControl
            v-model="cfp.doc.anonymise_proposals"
            size="md"
            type="checkbox"
            label="Anonymise Proposals?"
          />
          <span class="text-sm text-ink-gray-5"
            >The proposals will not show the details of the submitter to the public & reviewers
            until it is approved.</span
          >
        </div>
        <div class="flex flex-col gap-2">
          <FormControl
            v-model="cfp.doc.hide_review"
            size="md"
            type="checkbox"
            label="Hide Reviews"
          />
          <span class="text-sm text-ink-gray-5"
            >Hide the reviews section from the public proposal page.</span
          >
        </div>
        <div class="flex flex-col gap-2">
          <FormControl
            v-model="cfp.doc.hide_contact_info"
            type="checkbox"
            label="Hide Contact Info Field"
            size="md"
          />
          <span class="text-sm text-ink-gray-5"
            >Removes the optional "Contact Info" field from the speaker form.</span
          >
        </div>
        <div class="flex flex-col gap-2">
          <FormControl
            v-model="cfp.doc.require_speaker_photo"
            type="checkbox"
            label="Require Speaker Photo"
            size="md"
          />
          <span class="text-sm text-ink-gray-5"
            >If unchecked, speakers can submit without uploading a photo.</span
          >
        </div>
        <div class="flex flex-col gap-2">
          <FormControl
            v-model="cfp.doc.deadline"
            type="datetime"
            label="Submission Deadline"
            size="md"
            @change="onDeadlineChange"
          />
          <span class="text-sm text-ink-gray-5"
            >The form auto-closes once this date and time passes. Leave empty to keep it open and
            close the form manually with Publish/Unpublish.</span
          >
        </div>
        <div class="col-span-1 flex flex-col gap-2 md:col-span-2">
          <TextEditor
            large
            label="Form Description"
            placeholder="This description will be shown on the CFP form."
            :model-value="cfp.doc.cfp_form_description"
            @update:model-value="($event) => (cfp.doc.cfp_form_description = $event)"
          />
          <span class="text-sm text-ink-gray-5"
            >Shown as the guideline step for applicants. Leave empty to show the foundation's
            default guidelines instead. If filled, this replaces the default entirely — include
            everything applicants need, not just an addition to it.</span
          >
        </div>
        <div class="col-span-1 flex flex-col gap-2 md:col-span-2">
          <span class="text-base text-ink-gray-5">Allowed Session Types</span>
          <div class="grid grid-cols-2 gap-2">
            <FormControl
              v-for="type in SESSION_TYPES"
              :key="type"
              type="checkbox"
              :label="type"
              :model-value="isSessionTypeAllowed(cfp.doc.allowed_session_types, type)"
              size="md"
              @update:model-value="(val) => toggleSessionType(type, val)"
            />
          </div>
          <span class="text-sm text-ink-gray-5"
            >Restrict which session types applicants can choose from. Leave all checked to allow
            every type.</span
          >
        </div>
        <FormControl
          v-model="cfp.doc.override_session_categories"
          class="col-span-1 md:col-span-2"
          type="textarea"
          label="Override Session Categories"
          description='One category per line. Leave empty to use default category list. Include "Other" as one of the lines to let proposers type in their own custom category.'
          size="md"
        />
      </div>
    </div>
    <div>
      <div class="border-b-2 pb-2 font-semibold text-ink-gray-8">Standard Fields</div>
      <div class="grid gap-x-8 gap-y-6 py-4 sm:grid-cols-1 md:grid-cols-2">
        <FormControl
          v-for="(field, index) in standard_fields"
          :key="index"
          :size="'md'"
          :disabled="true"
          :type="field.type"
          :label="field.label"
          :description="field.description"
        />
      </div>
    </div>
    <div>
      <div class="border-b-2 pb-2 font-semibold text-ink-gray-8">Custom Fields</div>
      <div class="mt-4 flex flex-col gap-3">
        <FormControl
          v-model="cfp.doc.has_public_custom_responses"
          type="checkbox"
          label="Public Custom Responses"
          size="md"
        />
        <span class="text-sm text-ink-gray-5"
          >Show answers to these custom questions publicly on the proposal page. Be careful: do not
          make responses public if any question collects sensitive data such as phone numbers or
          email addresses.</span
        >
        <span class="text-sm text-ink-gray-5"
          >Fields of type "Check" appear as confirmation checkboxes on the final review step,
          instead of on the submission form.</span
        >
      </div>
      <Button
        class="mt-3"
        size="md"
        :icon-left="IconPlus"
        label="Add Custom Field"
        @click="() => (show_dialog = true)"
      />
      <ListView
        class="my-4"
        :columns="[
          {
            label: 'Question',
            key: 'question',
          },
          {
            label: 'Type',
            key: 'type',
          },
        ]"
        :rows="cfp.doc.cfp_custom_questions"
        :row-key="name"
        :options="{
          emptyState: {
            title: 'No Custom Questions Added.',
            description: 'You can add custom questions to this form.',
          },
          showTooltip: false,
          selectable: false,
          onRowClick: (row) => handleCustomRowEdit(row),
        }"
      />
    </div>
    <Dialog v-model:open="show_dialog" title="Add Custom Field" size="md">
      <div class="grid gap-x-8 gap-y-6 sm:grid-cols-1 md:grid-cols-2">
        <FormControl
          v-model="custom_field.question"
          class="col-span-2"
          size="md"
          type="text"
          label="Question"
          description="The question you want to ask the attendees."
        />
        <div>
          <FormControl
            v-model="custom_field.is_mandatory"
            size="md"
            type="checkbox"
            label="Is Mandatory"
            description="Whether the question is mandatory or not."
          />
          <div class="text-sm text-ink-gray-5">Whether the question is mandatory or not.</div>
        </div>
        <FormControl
          v-model="custom_field.type"
          size="md"
          type="select"
          label="Type"
          :options="[
            { label: 'Data', value: 'Data' },
            { label: 'Select', value: 'Select' },
            { label: 'Long Text', value: 'Long Text' },
            { label: 'Text Editor', value: 'Text Editor' },
            { label: 'Check', value: 'Check' },
            { label: 'Radio Group', value: 'Radio Group' },
          ]"
          description="The type of question you want to ask."
        />
        <FormControl
          v-if="custom_field.type === 'Select'"
          v-model="custom_field.options"
          class="col-span-2"
          size="md"
          type="textarea"
          label="Options"
          description="Options for the select field. Enter each option on a new line."
        />
        <FormControl
          v-model="custom_field.description"
          class="col-span-2"
          size="md"
          type="textarea"
          label="Description"
          description="Description for the question."
        />
      </div>
      <template #actions>
        <div
          class="grid grid-cols-1 gap-4"
          :class="inCustomEdit ? 'md:grid-cols-3' : 'md:grid-cols-2'"
        >
          <div v-if="inCustomEdit" class="col-span-2 grid grid-cols-2 gap-4">
            <Button label="Save" variant="solid" @click="updateCustomField" />
            <Button label="Delete" theme="red" @click="deleteCustomQuestion" />
          </div>
          <Button v-else label="Add Field" variant="solid" @click="addCustomField" />
          <Button label="Cancel" @click="() => (show_dialog = false)" />
        </div>
      </template>
    </Dialog>

    <FormActionBar :document-resource="cfp" :is-saving="cfp.save.loading" @save="updateCfpForm" />
  </div>
</template>
<script setup>
import { IconPlus, IconCancel, IconUpload } from '@tabler/icons-vue'
import { createDocumentResource, createResource, FormControl, Dialog } from 'frappe-ui'
import { ListView } from 'frappe-ui/experimental'
import { reactive, ref, watch, defineEmits, computed, inject } from 'vue'
import { useRoute } from 'vue-router'
import { toast } from 'vue-sonner'

import CopyToClipboardComponent from '@/components/CopyToClipboardComponent.vue'
import FormActionBar from '@/components/FormActionBar.vue'
import MessageBanner from '@/components/ui/MessageBanner.vue'
import TextEditor from '@/components/ui/TextEditor.vue'
import { SESSION_TYPES, isSessionTypeAllowed, getUpdatedAllowedSessionTypes } from '@/helpers/cfp'

const route = useRoute()

const cfp_form = createResource({
  url: 'frappe.client.get',
  params: {
    doctype: 'FOSS Event CFP',
    filters: {
      event: route.params.id,
    },
  },
  auto: true,
})

const event = inject('event')

const getCfpRoute = computed(() => {
  return `${window.location.origin}/${event.doc.route}/cfp`
})

const showReopenNudge = computed(() => {
  const saved = cfp.originalDoc
  return saved?.status === 'Closed' && !!saved?.deadline && new Date(saved.deadline) > new Date()
})

const standard_fields = [
  {
    label: 'Name',
    description: 'Full Name of the attendee',
    type: 'text',
  },
  {
    label: 'Email',
    description: 'Email of the attendee',
    type: 'select',
  },
  {
    label: 'Picture (URL)',
    description: 'URL for a publicly hosted photo',
    type: 'url',
  },
  {
    label: 'Designation',
    description: 'Designation of the attendee',
    type: 'text',
  },
  {
    label: 'Organization',
    description: 'Organization of the attendee',
    type: 'text',
  },
  {
    label: 'Speaker Bio',
    description: 'Short bio of the speaker',
    type: 'textarea',
  },
  {
    label: 'Is this your first talk?',
    type: 'select',
  },
  {
    label: 'Session Type',
    description: 'Type of session attendee is proposing',
    type: 'select',
  },
  {
    label: 'Session Title',
    description: 'Title of the session',
    type: 'text',
  },
  {
    label: 'Session Reference',
    description: 'Link relevant references for the talk.',
    type: 'url',
  },
  {
    label: 'Session Description',
    description: 'Description of the session',
    type: 'textarea',
  },
]

const toggleSessionType = (type, checked) => {
  const updated = getUpdatedAllowedSessionTypes(cfp.doc.allowed_session_types, type, checked)
  if (updated === null) {
    toast.error('Invalid Selection.', {
      description: 'At least one session type must remain allowed.',
    })
    return
  }
  cfp.doc.allowed_session_types = updated
}

let cfp = reactive({})

let custom_field = reactive({
  question: '',
  type: '',
  is_mandatory: 0,
  options: '',
  description: '',
})

watch(cfp_form, (newForm) => {
  cfp = createDocumentResource({
    doctype: 'FOSS Event CFP',
    name: newForm.data.name,
    fields: ['*'],
    auto: true,
    onSuccess: (doc) => {
      custom_field.idx = doc.cfp_custom_questions.length + 1
    },
  })
})

// DateTimePicker defaults a date-only pick to 00:00:00 (start of day), which
// reads as "deadline already passed" for that date. Bump it to end-of-day.
const onDeadlineChange = (value) => {
  if (value && value.endsWith(' 00:00:00')) {
    cfp.doc.deadline = value.slice(0, 10) + ' 23:59:50'
  }
}

const emit = defineEmits(['reloadDoc'])
const togglePublishForm = () => {
  const to_set_status = cfp.doc.status == 'Live' ? 'Closed' : 'Live'

  cfp.setValue.submit(
    { status: to_set_status },
    {
      onSuccess: () => {
        if (to_set_status == 'Live') {
          toast.success('CFP Form Published Successfully')
          emit('reloadDoc')
        } else {
          toast.warning('CFP Form Unpublished')
        }
      },
      onError: (err) => {
        toast.error('Failed to update CFP status')
        console.error(err)
      },
    },
  )
}

let show_dialog = ref(false)

const addCustomField = () => {
  cfp.doc.cfp_custom_questions.push(custom_field)
  custom_field = {
    idx: custom_field.idx + 1,
    question: '',
    type: '',
    is_mandatory: 0,
    options: '',
    description: '',
  }
  show_dialog.value = false
}

let inCustomEdit = ref(false)

const handleCustomRowEdit = (row) => {
  inCustomEdit.value = true
  custom_field = row
  show_dialog.value = true
}

const updateCustomField = () => {
  const index = cfp.doc.cfp_custom_questions.findIndex((field) => field.idx === custom_field.idx)
  cfp.doc.cfp_custom_questions[index] = custom_field
  show_dialog.value = false
  inCustomEdit.value = false
  custom_field = {
    idx: custom_field.idx + 1,
    question: '',
    type: '',
    is_mandatory: 0,
    options: '',
    description: '',
  }
}

const updateCfpForm = () => {
  cfp.save
    .submit()
    .then(() => {
      toast.success('CFP Form Updated Successfully')
    })
    .catch((error) => {
      toast.error('Failed to update CFP Form', {
        description: error.message,
      })
    })
}

const deleteCustomQuestion = () => {
  cfp.doc.cfp_custom_questions = cfp.doc.cfp_custom_questions.filter(
    (field) => field.idx !== custom_field.idx,
  )
  show_dialog.value = false
  inCustomEdit.value = false
  custom_field = {
    idx: custom_field.idx + 1,
    question: '',
    type: '',
    is_mandatory: 0,
    options: '',
    description: '',
  }
}
</script>
