<template>
  <!-- Main Section -->
  <div v-if="event.data" class="w-full">
    <EventHeader :event="event.data" class="p-4 md:p-8" />
    <hr />
    <div class="p-4 md:px-8 md:py-6">
      <div
        v-if="ticket_checkin_insights.data?.daily_data?.length"
        class="my-2 flex flex-col gap-4"
      >
        <div class="flex items-center justify-between gap-4">
          <div class="prose">
            <h4>Daily Check-in Insights</h4>
          </div>
          <Button
            label="Refresh"
            variant="subtle"
            size="sm"
            :loading="ticket_checkin_insights.loading"
            @click="ticket_checkin_insights.fetch()"
          >
            <template #prefix>
              <IconRefresh class="h-4 w-4" />
            </template>
          </Button>
        </div>
        <div class="grid grid-cols-1 gap-4 md:grid-cols-4">
          <TicketTierInsightCard
            v-for="day in ticket_checkin_insights.data.daily_data"
            :key="day.title"
            :tier="day"
          />
        </div>
      </div>

      <div class="mt-6 flex items-center justify-between gap-4">
        <div class="prose">
          <h2 class="mb-1">Attendee Check-Ins</h2>
          <p class="text-sm">Check in attendees as they arrive at the event.</p>
        </div>
        <Button
          label="Download CSV"
          size="sm"
          :icon-left="IconDownload"
          :loading="exporting"
          @click="exportCsv"
        />
      </div>

      <div class="my-4 flex flex-col gap-4">
        <!-- QR Scanner Toggle -->
        <Button
          class="!h-10 w-full md:!h-7 md:w-fit"
          variant="solid"
          :icon-left="IconQrcode"
          :label="showScanner ? 'Close Scanner' : 'Scan Ticket QR'"
          :aria-expanded="showScanner"
          @click="showScanner = !showScanner"
        />
        <QRTicketScanner v-model="showScanner" @scanned="handleScan" />

        <div class="grid grid-cols-2 gap-2 md:grid-cols-[2fr_1fr_1fr]">
          <FormControl
            v-model="search"
            class="col-span-2 md:col-span-1"
            type="search"
            label="Search"
            placeholder="Name or ticket ID"
            autocomplete="off"
          />
          <FormControl v-model="status" type="select" label="Show" :options="STATUS_OPTIONS" />
          <FormControl v-model="tier" type="select" label="Ticket tier" :options="tierOptions" />
        </div>

        <p class="text-sm text-ink-gray-6" role="status">
          <template v-if="loading && !attendees.length">Loading attendees…</template>
          <template v-else-if="loadFailed">Could not load attendees.</template>
          <template v-else-if="!total">No attendees found.</template>
          <template v-else>Showing {{ attendees.length }} of {{ total }} attendees</template>
        </p>

        <ul class="flex flex-col gap-2" :aria-busy="loading">
          <AttendeeCheckinCard
            v-for="attendee in attendees"
            :key="attendee.name"
            :attendee="attendee"
            @check-in="openDialog('confirm', attendee)"
            @manage="openDialog('manage', attendee)"
            @give-tshirt="openDialog('tshirt', attendee)"
          />
        </ul>

        <Button
          v-if="hasMore || loadFailed"
          class="!h-10 w-full md:mx-auto md:!h-7 md:w-fit"
          :label="loadFailed ? 'Try again' : 'Load more'"
          :loading="loading"
          @click="loadAttendees({ more: loadFailed ? failedMore : true })"
        />
      </div>
    </div>
  </div>

  <CheckinConfirmationDialog
    v-model="dialogs.confirm"
    :selected-attendee="selectedAttendee"
    @updated="updateAttendee"
  />
  <CheckinManageDialog
    v-model="dialogs.manage"
    :selected-attendee="selectedAttendee"
    @updated="updateAttendee"
    @give-tshirt="openDialog('tshirt', selectedAttendee)"
  />
  <GiveTshirtDialog
    v-model="dialogs.tshirt"
    :attendee="selectedAttendee"
    @updated="updateAttendee"
  />
</template>

<script setup>
import { IconDownload, IconQrcode, IconRefresh } from '@tabler/icons-vue'
import { Button, call, createResource, FormControl, usePageMeta } from 'frappe-ui'
import { debounce } from 'lodash-es'
import { computed, onUnmounted, provide, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { toast } from 'vue-sonner'

import AttendeeCheckinCard from '@/components/event/AttendeeCheckinCard.vue'
import CheckinConfirmationDialog from '@/components/event/CheckinConfirmationDialog.vue'
import CheckinManageDialog from '@/components/event/CheckinManageDialog.vue'
import GiveTshirtDialog from '@/components/event/GiveTshirtDialog.vue'
import QRTicketScanner from '@/components/event/QRTicketScanner.vue'
import TicketTierInsightCard from '@/components/event/TicketTierInsightCard.vue'
import EventHeader from '@/components/EventHeader.vue'
import { downloadCsv } from '@/helpers/csv'
import dayjs, { isCheckedInToday } from '@/helpers/date'
import { showError } from '@/helpers/utils'

const route = useRoute()
provide('route', route)

const STATUS_OPTIONS = [
  { label: 'Everyone', value: '' },
  { label: 'Not checked in today', value: 'not_checked_in' },
  { label: 'Checked in today', value: 'checked_in' },
  { label: 'T-shirt not given', value: 'tshirt_pending' },
]

const event = createResource({
  url: 'frappe.client.get',
  makeParams() {
    return { doctype: 'FOSS Chapter Event', name: route.params.id, fields: ['*'] }
  },
  auto: true,
})

usePageMeta(() => ({ title: `Check-ins | ${event.data?.event_name}` }))

const ticket_checkin_insights = createResource({
  url: 'fossunited.api.tickets.get_checkin_insights',
  makeParams() {
    return { event_id: route.params.id }
  },
  auto: true,
  onError(error) {
    toast.error(error.message)
  },
})

// Attendee list: searched on the server, one page at a time
const search = ref('')
const status = ref('')
const tier = ref('')
const attendees = ref([])
const total = ref(0)
const hasMore = ref(false)
const loading = ref(false)
const loadFailed = ref(false)

const PAGE_SIZE = 20
let failedMore = false // whether the failed request was for the next page
let latestRequest = 0
const updatedWhileLoading = new Map() // newer than what the running request returns
let lastLoaded = null // as it was sorted, to continue from

const tiers = createResource({
  url: 'fossunited.api.checkins.get_attendee_tiers',
  makeParams: () => ({ event_id: route.params.id }),
  auto: true,
})
const tierOptions = computed(() => [
  { label: 'All tiers', value: '' },
  ...(tiers.data || []).map((name) => ({ label: name, value: name })),
])

async function loadAttendees({ more = false } = {}) {
  // Typing starts a new request before the last one is back; only the latest may be shown
  const request = ++latestRequest
  updatedWhileLoading.clear()
  loading.value = true
  loadFailed.value = false
  try {
    const page = await call('fossunited.api.checkins.search_attendees', {
      event_id: route.params.id,
      search: search.value,
      status: status.value,
      tier: tier.value,
      after_name: more ? lastLoaded.full_name : '',
      after: more ? lastLoaded.name : '',
      limit: PAGE_SIZE,
    })
    if (request !== latestRequest) return
    // A renamed ticket can come up again on a later page
    const loaded = new Set(more ? attendees.value.map((a) => a.name) : [])
    const rows = page.attendees
      .filter((a) => !loaded.has(a.name))
      .map((a) => updatedWhileLoading.get(a.name) ?? a)
    attendees.value = more ? [...attendees.value, ...rows] : rows
    lastLoaded = page.attendees.at(-1) ?? lastLoaded
    if (!more) total.value = page.total
    hasMore.value = page.attendees.length === PAGE_SIZE
  } catch (err) {
    if (request !== latestRequest) return
    loadFailed.value = true
    failedMore = more
    showError(err, 'Could not load attendees')
  } finally {
    if (request === latestRequest) loading.value = false
  }
}

const loadAfterTyping = debounce(() => loadAttendees(), 300)
watch(search, loadAfterTyping)
watch([status, tier], () => loadAttendees())
onUnmounted(() => loadAfterTyping.cancel())
loadAttendees()

// Dialogs
const selectedAttendee = ref(null)
const dialogs = reactive({ confirm: false, manage: false, tshirt: false })

const openDialog = (name, attendee) => {
  selectedAttendee.value = attendee
  dialogs[name] = true
}

// The attendee stays in the list even if they no longer match the filter,
// so the volunteer sees that it worked
const updateAttendee = (updated) => {
  updatedWhileLoading.set(updated.name, updated)
  const index = attendees.value.findIndex((a) => a.name === updated.name)
  if (index !== -1) attendees.value[index] = updated
}

const showScanner = ref(false)

const handleScan = async (ticketId) => {
  showScanner.value = false
  try {
    const attendee = await call('fossunited.api.checkins.get_attendee_by_ticket', {
      event_id: route.params.id,
      ticket_id: ticketId,
    })
    if (!attendee) {
      toast.error('This ticket is not for this event')
      return
    }
    openDialog(isCheckedInToday(attendee) ? 'manage' : 'confirm', attendee)
  } catch (err) {
    showError(err, 'Could not look up the ticket')
  }
}

// Export: the only action that needs everyone, so it loads them on demand
const exporting = ref(false)

const tshirtGroup = (a) =>
  !a.wants_tshirt ? 'No T-shirt' : a.tshirt_delivered ? 'T-shirt Delivered' : 'T-shirt Pending'

const EXPORT_COLUMNS = [
  { label: 'Name', key: 'full_name' },
  { label: 'Ticket ID', key: 'name' },
  { label: 'Ticket Tier', key: 'tier' },
  { label: 'Bought T-shirt', exportValue: (a) => (a.wants_tshirt ? 'Yes' : 'No') },
  { label: 'T-shirt Delivered', exportValue: (a) => (a.tshirt_delivered ? 'Yes' : 'No') },
  {
    label: 'Check-in Status',
    exportValue: (a) =>
      a.checkin_data
        .map((c) => {
          const time = dayjs(c.check_in_time).format('DD MMM YYYY, hh:mm A')
          return c.checked_in_by ? `${time} by ${c.checked_in_by}` : time
        })
        .join('; ') || 'Not Checked-in',
  },
  {
    label: 'Check-in Group',
    exportValue: (a) =>
      a.checkin_data.length ? `Checked-in (${tshirtGroup(a)})` : 'Not Checked-in',
  },
  { label: 'T-shirt Group', exportValue: tshirtGroup },
]

const exportCsv = async () => {
  exporting.value = true
  try {
    const everyone = await call('fossunited.api.checkins.get_attendee_with_checkin_data', {
      event_id: route.params.id,
    })
    downloadCsv(everyone, EXPORT_COLUMNS, 'event-checkins')
  } catch (err) {
    showError(err, 'Could not download the attendees')
  } finally {
    exporting.value = false
  }
}
</script>
