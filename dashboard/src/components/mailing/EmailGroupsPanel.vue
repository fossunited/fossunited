<template>
  <div class="flex flex-col gap-2">
    <div class="flex items-center justify-between">
      <h3 class="text-lg font-semibold">Email Groups</h3>
      <Button
        v-if="canCreateCustomGroup"
        :icon-left="IconPlus"
        label="Create Group"
        size="sm"
        @click="openCreateDialog"
      />
    </div>

    <div v-if="groups.loading"><LoadingText /></div>
    <p v-else-if="!groups.data?.length" class="text-sm text-ink-gray-5">No email groups yet.</p>
    <List v-else divider="full" class="list-row-px-3">
      <ListRows v-slot="{ item, value }" :items="groups.data" row-key="name">
        <ListRow :value="value">
          <ListCell class="py-2">
            <span class="truncate font-medium">{{ getEmailGroupLabel(item) }}</span>
          </ListCell>
          <ListCell class="justify-end whitespace-nowrap py-2 text-sm text-ink-gray-5">
            {{ item.total_subscribers }} subscribers
          </ListCell>
          <ListCell v-if="item.group_type === 'Other'" class="justify-end py-2">
            <Button
              theme="red"
              variant="ghost"
              :icon-left="IconTrash"
              :aria-label="`Delete ${getEmailGroupLabel(item)}`"
              @click="groupPendingDelete = item"
            />
          </ListCell>
        </ListRow>
      </ListRows>
    </List>

    <!-- Create a custom group from a filter over CFP/RSVP/Ticket records -->
    <Dialog v-model:open="showCreateDialog" title="Create Email Group" size="lg">
      <template #default>
        <div class="flex flex-col gap-4">
          <FormControl
            v-model="form.title"
            label="Group Name"
            required
            placeholder="e.g. Workshop Speakers"
            :description="titleHint"
          />
          <FormControl
            v-model="form.source"
            type="select"
            label="Build From"
            :options="[{ label: 'Select a source', value: '' }, ...sourceOptions]"
          />
          <template v-if="selectedSource">
            <p class="text-sm text-ink-gray-5">
              Filters are optional. Leave any on "Any" to include everyone regardless of that
              field.
            </p>
            <FormControl
              v-for="field in selectedSource.filters"
              :key="field.fieldname"
              v-model="form.filters[field.fieldname]"
              :type="filterControlType(field)"
              :label="field.label"
              :options="filterControlOptions(field)"
            />
          </template>
        </div>
      </template>
      <template #actions>
        <Button
          class="w-full"
          variant="solid"
          label="Create"
          :disabled="!form.title || !form.source"
          :loading="createGroup.loading"
          @click="submitCreate"
        />
      </template>
    </Dialog>

    <Dialog
      v-model:open="showDeleteDialog"
      title="Delete email group?"
      :message="`This removes '${groupPendingDelete ? getEmailGroupLabel(groupPendingDelete) : ''}' and its subscriber list. This cannot be undone.`"
      theme="red"
      :actions="[
        { label: 'Delete', theme: 'red', onClick: submitDelete },
        { label: 'Cancel', onClick: () => (groupPendingDelete = null) },
      ]"
    />
  </div>
</template>

<script setup>
import { IconPlus, IconTrash } from '@tabler/icons-vue'
import { createResource, Dialog, FormControl, LoadingText } from 'frappe-ui'
import { List, ListRows, ListRow, ListCell } from 'frappe-ui/list'
import { computed, reactive, ref, watch } from 'vue'
import { toast } from 'vue-sonner'

import { getEmailGroupLabel } from '@/helpers/emailing'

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

// CFP Submission/RSVP/Ticket records only link to a "FOSS Chapter Event" via
// their own `event` field -- a custom group built from them makes no sense
// on a Chapter- or Hackathon-level mailing page, so the builder stays Event-only.
const canCreateCustomGroup = computed(() => props.document_type === 'FOSS Chapter Event')

const groups = createResource({
  url: 'fossunited.api.emailing.get_email_groups',
  makeParams() {
    return {
      reference_document: props.event,
      chapter: props.chapter,
      document_type: props.document_type,
    }
  },
  auto: true,
})

// Per-source filter whitelist. Ticket only applies to paid events, RSVP only
// to unpaid ones, so the backend narrows this down to the 2 usable sources.
const sources = createResource({
  url: 'fossunited.api.emailing.get_custom_group_sources',
  makeParams() {
    return { reference_document: props.event }
  },
  auto: true,
})

const sourceOptions = computed(
  () => sources.data?.map((s) => ({ label: s.label, value: s.value })) || [],
)
const selectedSource = computed(() => sources.data?.find((s) => s.value === form.source))

const emptyForm = () => ({ title: '', source: '', filters: {} })
const form = reactive(emptyForm())
const showCreateDialog = ref(false)
const groupPendingDelete = ref(null)
const showDeleteDialog = computed({
  get: () => !!groupPendingDelete.value,
  set: (val) => {
    if (!val) groupPendingDelete.value = null
  },
})

// Changing the source clears filters from the previous source -- they don't
// carry over since each source has its own whitelist of fieldnames.
watch(
  () => form.source,
  () => {
    form.filters = {}
  },
)

const titleHint = computed(() =>
  form.title ? `Will be saved as "${form.title}-${props.event}-Event"` : '',
)

// Select-type filters get an explicit "Any" option (not a blank one, so it
// doesn't read as unanswered); Check-type filters render as a Yes/No/Any
// select too, not a plain checkbox -- an unchecked box reads as "don't care",
// not as an explicit "No", so a checkbox would misfire filters.
const ANY_OPTION = { label: 'Any', value: '' }
const filterControlType = (field) => (field.fieldtype === 'Data' ? 'data' : 'select')
const filterControlOptions = (field) => {
  if (field.fieldtype === 'Check') {
    return [ANY_OPTION, { label: 'Yes', value: 'Yes' }, { label: 'No', value: 'No' }]
  }
  if (field.fieldtype === 'Select') {
    return [ANY_OPTION, ...field.options.map((o) => ({ label: o, value: o }))]
  }
  return undefined
}

const openCreateDialog = () => {
  Object.assign(form, emptyForm())
  showCreateDialog.value = true
}

const buildFilterParams = () => {
  const params = {}
  for (const field of selectedSource.value?.filters || []) {
    const value = form.filters[field.fieldname]
    if (value === '' || value === undefined || value === null) continue
    params[field.fieldname] = field.fieldtype === 'Check' ? (value === 'Yes' ? 1 : 0) : value
  }
  return params
}

const createGroup = createResource({
  url: 'fossunited.api.emailing.create_custom_email_group',
  makeParams() {
    // No document_type here -- the API hardcodes it to FOSS Chapter Event
    // itself, since CFP/RSVP/Ticket records are always filtered by `event`.
    return {
      reference_document: props.event,
      chapter: props.chapter,
      title: form.title,
      source: form.source,
      filters: buildFilterParams(),
    }
  },
  onSuccess(data) {
    toast.success(`"${data.title}" created with ${data.total_subscribers} subscribers`)
    showCreateDialog.value = false
    groups.reload()
  },
  onError(err) {
    showError(err, 'Could not create email group')
  },
})

const submitCreate = () => createGroup.fetch()

const deleteGroup = createResource({
  url: 'fossunited.api.emailing.delete_email_group',
  makeParams() {
    return { email_group: groupPendingDelete.value.name }
  },
  onSuccess() {
    toast.success('Email group deleted')
    groupPendingDelete.value = null
    groups.reload()
  },
  onError(err) {
    showError(err, 'Could not delete email group')
  },
})

const submitDelete = () => deleteGroup.fetch()
</script>
