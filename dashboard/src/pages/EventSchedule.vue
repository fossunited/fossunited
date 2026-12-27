<script setup>
import {
  IconArrowUpRight,
  IconPlus,
  IconTrash,
  IconX,
  IconHomeFilled,
  IconClock,
  IconSearch,
  IconChevronDown,
  IconMicrophone,
  IconBolt,
  IconSettings,
  IconUsersGroup,
  IconPresentation,
  IconStar,
  IconUsers,
  IconCoffee,
  IconCalendarEvent,
} from '@tabler/icons-vue'
import dayjs from 'dayjs'
import {
  createResource,
  FormControl,
  Dialog,
  ErrorMessage,
  DatePicker,
  Popover,
  Switch,
} from 'frappe-ui'
import { List, ListGroup, ListRows, ListRow, ListCell } from 'frappe-ui/list'
import { computed, inject, ref, watch, nextTick } from 'vue'
import { toast } from 'vue-sonner'

import DocsInfo from '@/components/DocsInfo.vue'
import { parseTime } from '@/helpers/date'
import { getFriendlyError, redirectRoute, showError, toggleDocField } from '@/helpers/utils'

// ── Category metadata ──────────────────────────────────────────────────────
// Icon + badge colour per category. Mirrors the icon set already used for the
// public agenda card (fossunited/templates/macros/agenda_card.html)
const CATEGORY_META = {
  Talk: { icon: IconMicrophone, theme: 'blue' },
  'Lightning Talk': { icon: IconBolt, theme: 'violet' },
  Workshop: { icon: IconSettings, theme: 'green' },
  'Panel Discussion': { icon: IconUsersGroup, theme: 'amber' },
  'Opening Note': { icon: IconPresentation, theme: 'amber' },
  'Invited Talk': { icon: IconStar, theme: 'violet' },
  'Birds of Feather(BoF)': { icon: IconUsers, theme: 'green' },
  Break: { icon: IconCoffee, theme: 'gray' },
  Other: { icon: IconCalendarEvent, theme: 'gray' },
}
const SCHEDULE_CATEGORIES = Object.keys(CATEGORY_META)
const CATEGORIES_WITHOUT_CFP = ['Opening Note', 'Break']
const CATEGORIES_REQUIRING_CFP = ['Lightning Talk', 'Workshop', 'Panel Discussion']

function categoryMeta(category) {
  return CATEGORY_META[category] || CATEGORY_META.Other
}

const DEFAULT_START_TIME = '10:00'
const DEFAULT_END_TIME = '10:30'

function formatTime(time) {
  return time ? parseTime(time).format('HH:mm') : '--:--'
}

function startTimeValue(item) {
  return item.start_time ? parseTime(item.start_time).valueOf() : Number.MAX_SAFE_INTEGER
}

const event = inject('event')

// ── Schedule, grouped by date ───────────────────────────────────────────────
const scheduleByDate = computed(() => {
  const grouped = {}
  for (const item of event.doc?.event_schedule || []) {
    const date = item.scheduled_date
    if (!date) continue
    ;(grouped[date] ||= []).push(item)
  }
  for (const items of Object.values(grouped)) {
    items.sort((a, b) => startTimeValue(a) - startTimeValue(b))
  }
  return grouped
})

// Dates shown: every day in the event's own start/end range, plus any date
// that already has a schedule item outside that range (added manually, or by
// a CSV sync) — so a date is never derived-away out from under real data.
const dateList = computed(() => {
  const dates = new Set()
  if (event.doc?.event_start_date && event.doc?.event_end_date) {
    let cursor = dayjs(event.doc.event_start_date).startOf('day')
    const end = dayjs(event.doc.event_end_date).startOf('day')
    while (cursor.isSame(end) || cursor.isBefore(end)) {
      dates.add(cursor.format('YYYY-MM-DD'))
      cursor = cursor.add(1, 'day')
    }
  }
  for (const date of Object.keys(scheduleByDate.value)) dates.add(date)
  for (const date of extraDates.value) dates.add(date)
  return [...dates].sort()
})

function formatDateLabel(date) {
  return dayjs(date).format('dddd, D MMMM YYYY')
}

// ── Add / remove an extra date (outside the event's own range) ─────────────
const extraDates = ref([])
const datePickerRef = ref(null)
function onDatePopoverOpen() {
  nextTick(() => datePickerRef.value?.$el.querySelector('input')?.focus())
}
function addExtraDate(date, close) {
  if (date && !dateList.value.includes(date)) extraDates.value.push(date)
  close?.()
}

// Collapse per date, manual only — no auto-collapse by item count.
const collapsedDates = ref(new Set())
function isExpanded(date) {
  return searchQuery.value.trim() ? true : !collapsedDates.value.has(date)
}
function toggleCollapse(date) {
  const next = new Set(collapsedDates.value)
  next.has(date) ? next.delete(date) : next.add(date)
  collapsedDates.value = next
}

// DOM-side search: filters the already-loaded schedule, no server round trip.
const searchQuery = ref('')
const hallFilter = ref('')
function visibleItems(date) {
  let items = scheduleByDate.value[date] || []
  if (hallFilter.value) items = items.filter((item) => item.hall === hallFilter.value)
  const q = searchQuery.value.trim().toLowerCase()
  if (!q) return items
  return items.filter((item) =>
    [item.title, item.category, item.hall].filter(Boolean).join(' ').toLowerCase().includes(q),
  )
}
const visibleDates = computed(() =>
  searchQuery.value.trim() || hallFilter.value
    ? dateList.value.filter((date) => visibleItems(date).length)
    : dateList.value,
)

// Sub-group a date's items by hall, in hall-options order, "No hall" last.
// A hall value an item still carries but that's no longer in Hall Options
// (removed after the item was assigned it) gets its own group, never dropped.
function hallGroups(date) {
  const items = visibleItems(date)
  const knownHalls = hallOptionsList.value
  const extraHalls = [
    ...new Set(
      items.map((item) => item.hall || '').filter((hall) => hall && !knownHalls.includes(hall)),
    ),
  ]
  const halls = [...knownHalls, ...extraHalls, '']
  return halls
    .map((hall) => ({ hall, items: items.filter((item) => (item.hall || '') === hall) }))
    .filter((group) => group.items.length)
}

// ── CFP submissions, approved + linked to this event only ──────────────────
const cfpSubmissions = createResource({
  url: 'frappe.client.get_list',
  makeParams: () => ({
    doctype: 'FOSS Event CFP Submission',
    filters: { event: event.doc?.name, status: 'Approved' },
    fields: ['name', 'talk_title', 'session_type'],
    limit_page_length: 99999,
  }),
  auto: false,
})
// Tied to the event's own identity, not mount: this route reuses one
// component instance across different events (no :key on the parent
// RouterView), so a mount-once fetch kept serving the first event's
// approved list after navigating to a different one. Skipping the falsy
// name also avoids firing once with `event: undefined` while the event
// document is still loading.
watch(
  () => event.doc?.name,
  (name) => {
    if (!name) return
    cfpSubmissions.fetch()
  },
  { immediate: true },
)

// A proposal can fill more than one slot (a workshop split by lunch). The picker
// hides proposals already in the schedule unless the organiser asks to see them.
const linkedCfpNames = computed(() =>
  (event.doc?.event_schedule || []).map((item) => item.linked_cfp).filter(Boolean),
)
const showScheduledProposals = ref(false)

function cfpOptions(currentItem) {
  const proposals = cfpSubmissions.data || []
  const isScheduledElsewhere = (cfp) =>
    linkedCfpNames.value.includes(cfp.name) && cfp.name !== currentItem?.linked_cfp
  const scheduledCount = proposals.filter(isScheduledElsewhere).length

  const options = proposals
    .filter((cfp) => showScheduledProposals.value || !isScheduledElsewhere(cfp))
    .map((cfp) => ({ label: cfp.talk_title, value: cfp.name }))

  // A Combobox custom option: an action row at the end of the list that keeps it open.
  const toggleRow = {
    type: 'custom',
    key: 'toggle-scheduled-proposals',
    label: showScheduledProposals.value
      ? 'Hide proposals already in the schedule'
      : `Show ${scheduledCount} already in the schedule`,
    keepOpen: true,
    condition: () => scheduledCount > 0,
    onClick: () => (showScheduledProposals.value = !showScheduledProposals.value),
  }
  return [...options, toggleRow]
}

function resolveCfp(cfpName, item) {
  item.linked_cfp = cfpName || ''
  if (!cfpName) return

  const cfp = (cfpSubmissions.data || []).find((c) => c.name === cfpName)
  if (!cfp) return
  item.title = cfp.talk_title
  item.category = cfp.session_type
}

// ── Hall options ────────────────────────────────────────────────────────────
const hallOptionsList = computed({
  get: () =>
    (event.doc.hall_options || '')
      .split('\n')
      .map((h) => h.trim())
      .filter(Boolean),
  set: (list) => (event.doc.hall_options = list.join('\n')),
})
const newHallOption = ref('')
function saveHallOptions() {
  event.setValue
    .submit({ hall_options: event.doc.hall_options })
    .catch((error) => showError(error, 'Failed to update hall options'))
}
function addHallOption() {
  const option = newHallOption.value.trim()
  if (!option || hallOptionsList.value.includes(option)) return
  hallOptionsList.value = [...hallOptionsList.value, option]
  newHallOption.value = ''
  saveHallOptions()
}
function removeHallOption(option) {
  hallOptionsList.value = hallOptionsList.value.filter((o) => o !== option)
  if (hallFilter.value === option) hallFilter.value = ''
  saveHallOptions()
}

// ── Add / edit / delete a schedule item ─────────────────────────────────────
// selectedItem is always a draft: a plain copy, never the live array entry.
// It's only merged into event.doc.event_schedule (by row `name`, for an
// existing item) at the moment Save succeeds, so an edit left open, or a
// dialog closed without saving, never leaks into some other, unrelated save.
const showItemDialog = ref(false)
const selectedItem = ref(null)
const errorMessages = ref('')
const saving = ref(false)

// Speakers typed for an item with no linked proposal, in the row's documented
// speakers JSON format: {"speakers": [{name, designation, organization, profile, image}]}.
const speakerRows = ref([])

function readSpeakerRows(raw) {
  if (!raw) return []
  return JSON.parse(raw).speakers || []
}

// A category that takes no proposal counts as unlinked, even before save clears linked_cfp.
function takesTypedSpeakers(item) {
  const hasProposal = item.linked_cfp && !CATEGORIES_WITHOUT_CFP.includes(item.category)
  return !hasProposal && item.category !== 'Break'
}

function addSpeakerRow() {
  speakerRows.value.push({ name: '', image: '', profile: '' })
}

function openNewItem(date) {
  const existing = scheduleByDate.value[date] || []
  const lastWithEnd = existing.filter((item) => item.end_time).at(-1)
  selectedItem.value = {
    is_new: true,
    scheduled_date: date,
    title: '',
    start_time: lastWithEnd ? lastWithEnd.end_time : DEFAULT_START_TIME,
    end_time: lastWithEnd ? '' : DEFAULT_END_TIME,
  }
  speakerRows.value = []
  showScheduledProposals.value = false
  errorMessages.value = ''
  showItemDialog.value = true
}

function openEditItem(item) {
  selectedItem.value = { ...item }
  speakerRows.value = readSpeakerRows(item.speakers)
  showScheduledProposals.value = false
  errorMessages.value = ''
  showItemDialog.value = true
}

function validateItem(item) {
  const errors = []
  if (!item.title) errors.push('Title is required')
  if (!item.category) errors.push('Category is required')
  if (!item.hall) errors.push('Hall is required')
  if (!item.start_time) errors.push('Start Time is required')
  if (!item.end_time) errors.push('End Time is required')

  if (CATEGORIES_WITHOUT_CFP.includes(item.category)) item.linked_cfp = ''
  if (CATEGORIES_REQUIRING_CFP.includes(item.category) && !item.linked_cfp) {
    errors.push('Linked Proposal is required')
  }
  if (
    item.start_time &&
    item.end_time &&
    !parseTime(item.end_time).isAfter(parseTime(item.start_time))
  ) {
    errors.push('End Time must be after Start Time')
  }
  return errors
}

// Builds the next full table (never mutates event.doc.event_schedule
// directly) and reindexes idx by position, then submits it as one value.
// event.setValue.submit snapshots the doc before applying this, and restores
// that snapshot itself if the request fails — so a failed save never leaves
// a half-applied edit behind.
function saveSchedule(items) {
  const reindexed = items.map((item, index) => {
    const { is_new, ...rest } = item
    return { ...rest, idx: index + 1 }
  })
  return event.setValue.submit({ event_schedule: reindexed })
}

async function saveItem() {
  const errors = validateItem(selectedItem.value)
  if (errors.length) {
    errorMessages.value = errors.join('\n')
    return
  }
  errorMessages.value = ''

  const speakers = speakerRows.value.filter((speaker) => speaker.name?.trim())
  selectedItem.value.speakers =
    takesTypedSpeakers(selectedItem.value) && speakers.length ? JSON.stringify({ speakers }) : ''

  const current = event.doc.event_schedule
  let updated
  if (selectedItem.value.is_new) {
    updated = [...current, selectedItem.value]
  } else {
    const index = current.findIndex((row) => row.name === selectedItem.value.name)
    if (index === -1) {
      errorMessages.value = 'This item no longer exists. It may have been changed elsewhere.'
      return
    }
    updated = current.map((row, i) => (i === index ? { ...row, ...selectedItem.value } : row))
  }

  saving.value = true
  try {
    await saveSchedule(updated)
    showItemDialog.value = false
    toast.info('Schedule updated')
  } catch (error) {
    errorMessages.value = getFriendlyError(error).message
  } finally {
    saving.value = false
  }
}

const showDeleteItemDialog = ref(false)
async function deleteItem() {
  const current = event.doc.event_schedule
  const index = current.findIndex((row) => row.name === selectedItem.value.name)
  if (index === -1) {
    showDeleteItemDialog.value = false
    showItemDialog.value = false
    return
  }

  saving.value = true
  try {
    await saveSchedule(current.filter((_, i) => i !== index))
    showDeleteItemDialog.value = false
    showItemDialog.value = false
    toast.info('Schedule item removed')
  } catch (error) {
    showDeleteItemDialog.value = false
    showError(error, 'Failed to remove schedule item')
  } finally {
    saving.value = false
  }
}

function toggleShowSchedule(value) {
  toggleDocField(
    event,
    'show_schedule',
    value,
    'Schedule visibility updated',
    'Failed to update schedule visibility',
  )
}

function saveScheduleDescription() {
  event.setValue
    .submit({ schedule_page_description: event.doc.schedule_page_description })
    .then(() => toast.success('Schedule page description updated successfully'))
    .catch((error) => showError(error, 'Failed to update schedule page description'))
}
</script>

<template>
  <div v-if="event.doc" class="mx-auto flex max-w-2xl flex-col gap-6 p-6">
    <div class="prose">
      <h2 class="mb-0 font-bold">Event Schedule</h2>
    </div>

    <DocsInfo
      message="Please find platform docs for adding event schedule"
      docs-url="https://docs.fossunited.org/event-schedule"
    />

    <Switch
      :model-value="!!event.doc.show_schedule"
      class="max-w-md !px-0"
      :disabled="event.setValue.loading"
      label="Show Schedule"
      description="Show the schedule on the event page and the public schedule page"
      @update:model-value="toggleShowSchedule"
    />

    <Button
      class="w-fit"
      size="sm"
      variant="ghost"
      label="Go to Schedule Page"
      :icon-right="IconArrowUpRight"
      @click="redirectRoute(`${event.doc?.route}/schedule`)"
    />

    <div class="flex flex-col gap-2">
      <FormControl
        v-model="event.doc.schedule_page_description"
        type="textarea"
        size="sm"
        label="Schedule Page Description"
        description="Input markdown and can embed Html. Shown at the top of this event's schedule page."
        class="[&_textarea]:min-h-[80px]"
      />
      <Button
        class="w-fit"
        size="sm"
        variant="subtle"
        label="Save Description"
        @click="saveScheduleDescription"
      />
    </div>

    <!-- Hall options -->
    <div class="flex flex-col gap-2">
      <div class="flex items-center gap-2">
        <IconHomeFilled class="h-3.5 w-3.5 text-ink-gray-5" />
        <span class="text-xs uppercase text-ink-gray-5">Hall Options</span>
      </div>
      <div class="flex flex-wrap gap-2">
        <div
          v-for="option in hallOptionsList"
          :key="option"
          class="rounded-xs flex items-center gap-2 border bg-surface-gray-1 p-1 text-sm"
        >
          {{ option }}
          <button type="button" aria-label="Delete hall" @click="removeHallOption(option)">
            <IconX class="h-3 w-3" />
          </button>
        </div>
      </div>
      <!-- Small and right under the chips, on purpose: this must not read as
           the page search bar below. -->
      <div class="flex gap-2">
        <FormControl
          v-model="newHallOption"
          size="sm"
          placeholder="New hall name"
          class="w-48"
          @keydown.enter.prevent="addHallOption"
        />
        <Button size="sm" variant="subtle" label="Add" @click="addHallOption" />
      </div>
    </div>

    <hr />

    <!-- Search + hall filter -->
    <div class="flex gap-2">
      <FormControl
        v-model="searchQuery"
        size="sm"
        placeholder="Search schedule items"
        class="flex-1"
      >
        <template #prefix><IconSearch class="h-4 w-4 text-ink-gray-5" /></template>
      </FormControl>
      <div v-if="hallOptionsList.length > 1" class="w-40 shrink-0">
        <FormControl
          v-model="hallFilter"
          type="select"
          size="sm"
          :options="[
            { label: 'All halls', value: '' },
            ...hallOptionsList.map((h) => ({ label: h, value: h })),
          ]"
        />
      </div>
    </div>

    <!-- Schedule, one list, grouped by date -->
    <List class="list-row-px-3">
      <ListGroup
        v-for="date in visibleDates"
        :key="date"
        :label="formatDateLabel(date)"
        class="mb-6"
      >
        <template #label>
          <div class="flex w-full items-center justify-between">
            <button type="button" class="flex items-center gap-1.5" @click="toggleCollapse(date)">
              <IconChevronDown
                class="h-3.5 w-3.5 transition-transform"
                :class="{ '-rotate-90': !isExpanded(date) }"
              />
              <span>{{ formatDateLabel(date) }}</span>
            </button>
            <Button
              size="sm"
              variant="subtle"
              :icon-left="IconPlus"
              label="Add"
              @click="openNewItem(date)"
            />
          </div>
        </template>

        <div v-show="isExpanded(date)" class="space-y-4">
          <div v-if="!hallGroups(date).length" class="py-4 text-center text-sm text-ink-gray-5">
            No items yet
          </div>
          <div
            v-for="group in hallGroups(date)"
            :key="group.hall || '_'"
            :class="{ 'pl-4': hallGroups(date).length > 1 }"
          >
            <div
              v-if="hallGroups(date).length > 1"
              class="pb-1 pt-2 text-xs uppercase text-ink-gray-5 list-row-px-3"
            >
              {{ group.hall || 'No hall' }}
            </div>
            <ListRows v-slot="{ item, value }" :items="group.items" row-key="idx">
              <ListRow :value="value" @click="openEditItem(item)">
                <ListCell class="py-2">
                  <div
                    class="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-surface-gray-2"
                  >
                    <component :is="categoryMeta(item.category).icon" class="h-4 w-4" />
                  </div>
                </ListCell>
                <ListCell class="py-2">
                  <div class="flex min-w-0 flex-col">
                    <span class="truncate font-medium">{{ item.title || 'Untitled' }}</span>
                    <span class="truncate text-sm text-ink-gray-5">{{ item.category }}</span>
                  </div>
                </ListCell>
                <ListCell class="justify-end whitespace-nowrap py-2 text-sm text-ink-gray-5">
                  <IconClock class="h-3.5 w-3.5" />
                  {{ formatTime(item.start_time) }}–{{ formatTime(item.end_time) }}
                </ListCell>
              </ListRow>
            </ListRows>
          </div>
        </div>
      </ListGroup>
    </List>

    <Popover @open="onDatePopoverOpen">
      <template #trigger>
        <Button label="Add Another Date" variant="outline" :icon-left="IconPlus" class="w-fit" />
      </template>
      <template #default="{ close }">
        <DatePicker
          ref="datePickerRef"
          placeholder="Select a date"
          @change="(date) => addExtraDate(date, close)"
        />
      </template>
    </Popover>

    <!-- Add / edit schedule item -->
    <Dialog
      v-model:open="showItemDialog"
      :title="selectedItem?.is_new ? 'Add Schedule Item' : 'Edit Schedule Item'"
      size="lg"
    >
      <template #default>
        <div v-if="selectedItem" class="flex flex-col gap-4">
          <FormControl
            label="Category"
            type="select"
            :options="SCHEDULE_CATEGORIES"
            :model-value="selectedItem.category"
            @update:model-value="selectedItem.category = $event"
          />
          <FormControl
            v-if="!CATEGORIES_WITHOUT_CFP.includes(selectedItem.category)"
            label="Linked Proposal"
            type="combobox"
            variant="outline"
            description="Approved submissions for this event."
            :options="cfpOptions(selectedItem)"
            :model-value="selectedItem.linked_cfp"
            @update:model-value="resolveCfp($event, selectedItem)"
          />
          <FormControl v-model="selectedItem.title" label="Title" required />
          <FormControl
            v-model="selectedItem.hall"
            label="Hall"
            type="select"
            :options="['', ...hallOptionsList]"
          />
          <div class="grid grid-cols-3 gap-2">
            <FormControl
              v-model="selectedItem.scheduled_date"
              label="Date"
              type="select"
              :options="dateList.map((date) => ({ label: formatDateLabel(date), value: date }))"
            />
            <FormControl v-model="selectedItem.start_time" label="Start Time" type="time" />
            <FormControl v-model="selectedItem.end_time" label="End Time" type="time" />
          </div>
          <fieldset v-if="takesTypedSpeakers(selectedItem)" class="flex flex-col gap-2">
            <legend class="mb-2 text-sm text-ink-gray-7">
              Speakers (for items without a linked proposal)
            </legend>
            <div
              v-for="(speaker, index) in speakerRows"
              :key="index"
              class="grid grid-cols-2 gap-2 rounded-6 border border-outline-gray-2 p-2"
            >
              <FormControl v-model="speaker.name" label="Name" />
              <FormControl v-model="speaker.image" label="Photo URL" />
              <FormControl v-model="speaker.profile" label="Social Link" />
              <Button
                class="self-end"
                theme="red"
                variant="ghost"
                :icon-left="IconTrash"
                label="Remove"
                :aria-label="`Remove speaker ${index + 1}`"
                @click="speakerRows.splice(index, 1)"
              />
            </div>
            <Button
              class="w-fit"
              size="sm"
              variant="subtle"
              :icon-left="IconPlus"
              label="Add Speaker"
              @click="addSpeakerRow"
            />
          </fieldset>
          <FormControl v-model="selectedItem.talk_video" label="Talk Video Link" />
          <ErrorMessage v-if="errorMessages" :message="errorMessages" />
        </div>
      </template>
      <template #actions>
        <div class="flex justify-between gap-2">
          <Button
            v-if="!selectedItem?.is_new"
            theme="red"
            variant="ghost"
            :icon-left="IconTrash"
            label="Delete"
            :disabled="saving"
            @click="showDeleteItemDialog = true"
          />
          <Button
            variant="solid"
            label="Save"
            class="ml-auto"
            :loading="saving"
            @click="saveItem"
          />
        </div>
      </template>
    </Dialog>

    <Dialog
      v-model:open="showDeleteItemDialog"
      title="Delete schedule item?"
      message="This cannot be undone."
      theme="red"
      :actions="[
        { label: 'Delete', theme: 'red', onClick: deleteItem },
        { label: 'Cancel', onClick: () => (showDeleteItemDialog = false) },
      ]"
    />
  </div>
</template>
