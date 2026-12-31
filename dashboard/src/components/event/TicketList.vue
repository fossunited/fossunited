<template>
  <div class="prose">
    <h3 class="mb-1">Attendee List</h3>
    <p class="text-sm">List of attendees for this event.</p>
  </div>
  <SearchListView
    v-if="attendeesList.data"
    :rows="tickets"
    :columns="columns"
    row-key="id"
    group-by="tier"
    search-placeholder="Search attendees..."
    item-label="attendees"
    export-filename="event_attendees"
    :export-columns="[{ label: 'Tier', key: 'tier' }, ...columns]"
    :options="{
      selectable: false,
      emptyState: {
        title: 'No attendees yet',
        description: 'Attendees will appear once they register.',
      },
    }"
  >
    <template #group-header="{ group }">
      <span class="text-base-medium"> {{ group.group }} ({{ group.rows.length }}) </span>
    </template>

    <template #cell="{ item, column }">
      <Checkbox v-if="column.key === 'wants_tshirt'" :model-value="item" disabled />
      <div v-else class="truncate text-wrap text-sm">{{ item || '-' }}</div>
    </template>
  </SearchListView>
  <div v-if="attendeesList.loading" class="flex h-[220px] w-full items-center justify-center">
    <LoadingIndicator class="h-5 w-5" />
  </div>
</template>

<script setup>
import { createResource, LoadingIndicator, Checkbox } from 'frappe-ui'
import { defineProps, computed } from 'vue'

import SearchListView from '@/components/ui/SearchListView.vue'
import { showError } from '@/helpers/utils'

const props = defineProps({
  event: { type: Object, required: true },
})

const attendeesList = createResource({
  url: 'fossunited.api.tickets.get_tickets_with_custom_fields',
  makeParams() {
    return { event_id: props.event.data.name }
  },
  auto: true,
  debounce: 500,
  onError: (err) => showError(err, 'Failed to load tickets'),
})

const ticket_form = createResource({
  url: 'frappe.client.get',
  params: {
    doctype: 'FOSS Chapter Event',
    name: props.event.data.name,
    fields: ['custom_fields'],
  },
  auto: true,
})

const tickets = computed(() => attendeesList.data || [])

const columns = computed(() => [
  { label: 'Name', key: 'full_name', width: '200px' },
  { label: 'Designation', key: 'designation', width: '200px' },
  { label: 'Organization', key: 'organization', width: '200px' },
  { label: 'T-shirt Addon', key: 'wants_tshirt', width: '100px' },
  { label: 'Tshirt Size', key: 'tshirt_size', width: '100px' },
  ...(ticket_form.data?.custom_fields || []).map((f) => ({
    label: f.label,
    key: f.field_name,
    width: '200px',
  })),
])
</script>
