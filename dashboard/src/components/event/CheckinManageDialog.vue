<template>
  <Dialog v-model:open="showDialog" class="z-50" title="Manage Attendee">
    <template v-if="selectedAttendee">
      <div class="flex flex-col gap-4">
        <div class="space-y-2">
          <div class="text-sm-medium uppercase">Details</div>
          <div class="rounded-1 bg-surface-gray-1 p-2 font-mono text-sm">
            <p class="leading-5">
              Name: {{ selectedAttendee.full_name }}
              <br />
              Ticket ID: {{ selectedAttendee.name }}
              <br />
              Tier: {{ selectedAttendee.tier }}
              <br />
              Has Tshirt Add-on:
              {{ selectedAttendee.wants_tshirt ? 'Yes' : 'No' }}
              <br />
            </p>
            <p v-if="selectedAttendee.wants_tshirt" class="leading-5">
              <span>Tshirt Size: {{ selectedAttendee.tshirt_size }}</span>
              <br />
              <span
                >Tshirt Assigned:
                <span
                  :class="
                    selectedAttendee.tshirt_delivered ? 'text-ink-green-6' : 'text-ink-red-8'
                  "
                >
                  {{ selectedAttendee.tshirt_delivered ? 'Yes' : 'No' }}
                </span>
              </span>
            </p>
            <div class="my-3 border-b-2 border-dashed border-gray-600"></div>
            <div class="flex flex-col gap-2">
              <div class="text-sm-medium uppercase">Check-ins</div>
              <div
                v-for="(data, index) in selectedAttendee.checkin_data"
                :key="index"
                class="flex gap-2"
              >
                <span>-></span>
                <span>
                  {{ dayjs(data.check_in_time).format('DD MMM YYYY, h:mm A') }}
                  <template v-if="data.checked_in_by">by {{ data.checked_in_by }}</template>
                </span>
              </div>
            </div>
          </div>
          <Button
            v-if="isCheckedInToday(selectedAttendee)"
            class="border-outline-orange-1 !text-sm text-ink-amber-6 hover:border-orange-400"
            :icon-left="IconAlertTriangle"
            label="Undo Check-In for Today"
            size="sm"
            variant="outline"
            :loading="undoAttendeeCheckin.loading"
            @click="undoAttendeeCheckin.fetch()"
          />
        </div>
        <div v-if="selectedAttendee.wants_tshirt && !selectedAttendee.tshirt_delivered">
          <hr class="mb-4" />
          <div class="text-sm-medium uppercase">Assign T-shirt</div>
          <p class="mt-1 text-sm leading-5">
            <span class="text-ink-amber-6">Pending</span> T-shirt assignment.
            <br />
            Click the button below when you have assigned a T-shirt to the attendee.
          </p>
          <Button
            class="mt-2"
            label="Mark as Assigned"
            size="sm"
            variant="solid"
            :loading="assignTshirt.loading"
            loading-text="Assigning..."
            @click="assignTshirt.fetch()"
          />
        </div>
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { IconAlertTriangle } from '@tabler/icons-vue'
import dayjs from 'dayjs'
import { Button, createResource, Dialog } from 'frappe-ui'
import { inject } from 'vue'

import { isCheckedInToday } from '@/helpers/date'
import { showError } from '@/helpers/utils'

const props = defineProps({
  selectedAttendee: {
    type: Object,
    default: null,
  },
})

const route = inject('route')
const emit = defineEmits(['updated'])

const showDialog = defineModel({
  type: Boolean,
  default: false,
})

const assignTshirt = createResource({
  url: 'fossunited.api.checkins.assign_tshirt',
  makeParams() {
    return {
      event_id: route.params.id,
      attendee: { name: props.selectedAttendee.name },
    }
  },
  onSuccess(attendee) {
    showDialog.value = false
    emit('updated', attendee)
  },
  onError: (err) => showError(err, 'Could not assign the T-shirt'),
})

const undoAttendeeCheckin = createResource({
  url: 'fossunited.api.checkins.undo_attendee_checkin',
  makeParams() {
    return {
      event_id: route.params.id,
      attendee: { name: props.selectedAttendee.name },
    }
  },
  onSuccess(attendee) {
    showDialog.value = false
    emit('updated', attendee)
  },
  onError: (err) => showError(err, 'Could not undo the check-in'),
})
</script>
