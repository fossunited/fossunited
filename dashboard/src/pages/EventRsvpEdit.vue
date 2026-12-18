<template>
  <div v-if="rsvp_form.data && rsvp.doc" class="flex flex-col gap-4 px-4 py-8 md:p-8">
    <div class="flex flex-col justify-between gap-2 md:flex-row-reverse">
      <div class="flex items-center gap-2">
        <Button
          class="w-fit"
          size="md"
          :theme="rsvp.doc.is_closed ? 'green' : 'red'"
          :icon-left="rsvp.doc.is_closed ? IconUpload : IconCancel"
          :label="rsvp.doc.is_closed ? 'Open RSVP' : 'Close RSVP'"
          :disabled="rsvp.setValue.loading"
          @click="toggleCloseRsvp"
        />
        <Button size="md" variant="solid" label="Update Form" @click="updateRsvpForm" />
      </div>
    </div>
    <div>
      <div class="grid grid-cols-1 gap-x-8 gap-y-6 md:grid-cols-2">
        <div class="flex flex-col gap-3">
          <div class="text-md-semibold">
            <span>RSVP Form is </span>
            <span v-if="!effectivelyClosed" class="text-ink-green-6">Open</span>
            <span v-else class="text-red-500">Closed</span>
          </div>
          <span v-if="!effectivelyClosed" class="text-sm text-ink-gray-5">
            Closing RSVP will stop accepting new responses.
          </span>
          <span v-else-if="rsvp.doc.is_closed" class="text-sm text-ink-gray-5">
            Reopen RSVP to start accepting responses again.
          </span>
          <span v-else class="text-sm text-ink-gray-5">
            Closed automatically: the deadline has passed. Move the deadline to reopen.
          </span>
        </div>
        <div class="flex flex-col gap-2 text-base">
          <span>Route of the RSVP form</span>
          <CopyToClipboardComponent :route="whole_route" />
        </div>
      </div>
    </div>

    <div class="my-4 flex flex-col gap-6">
      <div class="border-b-2 pb-2 font-semibold text-ink-gray-8">Edit Details</div>
      <div class="grid grid-cols-1 gap-6 md:grid-cols-3">
        <div class="flex flex-col gap-1.5">
          <FormControl
            v-model="rsvp.doc.allow_edit"
            type="checkbox"
            label="Allow RSVP Edit"
            size="md"
          />
          <p class="text-xs text-ink-gray-5">Allow users to edit their RSVP after submission.</p>
        </div>
        <FormControl
          v-model="rsvp.doc.max_rsvp_count"
          size="md"
          type="number"
          label="Max RSVP Count"
          description="Maximum RSVP Count for the event. Default is 100."
        />
        <FormControl
          v-model="rsvp.doc.deadline"
          type="datetime"
          label="Deadline"
          size="md"
          description="RSVP closes automatically after this. Pick a specific time (e.g. 11:59 PM) for an end-of-day cutoff. Leave blank to close at the event end time."
        />
        <div class="flex flex-col gap-1.5">
          <div class="flex items-center gap-2">
            <Switch v-model="rsvp.doc.requires_host_approval" />
            <span class="text-sm-medium text-ink-gray-8">Requires organizer approval</span>
          </div>
          <p class="text-xs leading-relaxed text-ink-gray-5">
            When enabled, attendees must be accepted or denied via the
            <RouterLink :to="`/event/${route.params.id}/rsvp/insights`" class="underline">
              insights
            </RouterLink>
            tab to confirm them. They will receive an email based on rejection or acceptance.
          </p>
        </div>
        <TextEditor
          label="RSVP Form Description"
          class="col-span-1 md:col-span-3"
          placeholder="This description will be shown on the RSVP form."
          :model-value="rsvp.doc.rsvp_description"
          @update:model-value="($event) => (rsvp.doc.rsvp_description = $event)"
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
        :rows="rsvp.doc.custom_questions"
        :row-key="name"
        :options="{
          emptyState: {
            title: 'No Custom Questions Added.',
            description: 'You can add custom questions to this form.',
          },
          showTooltip: false,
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
            { label: 'Text', value: 'Data' },
            { label: 'Select', value: 'Select' },
            { label: 'Long Text', value: 'Long Text' },
            { label: 'Text Editor', value: 'Text Editor' },
            { label: 'Checkbox', value: 'Check' },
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

    <FormActionBar
      :document-resource="rsvp"
      :is-saving="rsvp.save.loading"
      @save="updateRsvpForm"
    />
  </div>
</template>
<script setup>
import { IconPlus, IconCancel, IconUpload } from '@tabler/icons-vue'
import { createDocumentResource, createResource, FormControl, Dialog, Switch } from 'frappe-ui'
import { ListView } from 'frappe-ui/experimental'
import { computed, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { toast } from 'vue-sonner'

import FormActionBar from '@/components/FormActionBar.vue'
import TextEditor from '@/components/ui/TextEditor.vue'
import { toggleDocField } from '@/helpers/utils'

import CopyToClipboardComponent from '../components/CopyToClipboardComponent.vue'

const route = useRoute()

const rsvp_form = createResource({
  url: 'frappe.client.get',
  params: {
    doctype: 'FOSS Event RSVP',
    filters: {
      event: route.params.id,
    },
  },
  auto: true,
})

const standard_fields = [
  {
    label: 'Name',
    description: 'Full Name of the attendee',
    type: 'text',
  },
  {
    label: "I'm a",
    description: 'Current Profession of the attendee',
    type: 'select',
  },
]

let rsvp = reactive({})
let whole_route = ref('')

let custom_field = reactive({
  question: '',
  type: '',
  is_mandatory: 0,
  options: '',
  description: '',
})

watch(rsvp_form, (newForm) => {
  rsvp = createDocumentResource({
    doctype: 'FOSS Event RSVP',
    name: newForm.data.name,
    fields: ['*'],
    auto: true,
    onSuccess: (doc) => {
      whole_route.value = `${window.location.origin}/${doc.route}`
      custom_field.idx = doc.custom_questions.length + 1
    },
  })
})

// Deadline-based closure, shown alongside the manual is_closed toggle but
// never driving it -- the button always controls is_closed only. Doesn't
// know the event's own end date (not fetched on this page), so this misses
// the server's deadline-less fallback to event end; that path still blocks
// submission server-side (is_rsvp_closed), it just won't show here.
const deadlinePassed = computed(
  () => !!rsvp.doc?.deadline && new Date(rsvp.doc.deadline) < new Date(),
)
const effectivelyClosed = computed(() => !!rsvp.doc?.is_closed || deadlinePassed.value)

const toggleCloseRsvp = () => {
  const value = !rsvp.doc.is_closed
  toggleDocField(
    rsvp,
    'is_closed',
    value,
    value ? 'RSVP Closed' : 'RSVP Reopened',
    'Failed to update RSVP status',
  )
}

let show_dialog = ref(false)

const addCustomField = () => {
  rsvp.doc.custom_questions.push(custom_field)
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
  const index = rsvp.doc.custom_questions.findIndex((field) => field.idx === custom_field.idx)
  rsvp.doc.custom_questions[index] = custom_field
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

const updateRsvpForm = () => {
  rsvp.save
    .submit()
    .then(() => {
      toast.success('RSVP Form Updated Successfully')
    })
    .catch((error) => {
      toast.error('Failed to update RSVP Form', {
        description: error.message,
      })
    })
}

const deleteCustomQuestion = () => {
  rsvp.doc.custom_questions = rsvp.doc.custom_questions.filter(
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
