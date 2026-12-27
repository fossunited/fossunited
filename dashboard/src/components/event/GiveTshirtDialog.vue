<template>
  <Dialog v-model:open="showDialog" class="z-50" title="Give T-shirt?">
    <p v-if="attendee" class="text-base leading-6 text-ink-gray-8">
      Give a T-shirt of size
      <strong>{{ attendee.tshirt_size || 'unknown' }}</strong> to
      <strong>{{ attendee.full_name }}</strong>?
    </p>
    <template #actions>
      <div class="grid grid-cols-2 gap-2">
        <Button label="Cancel" @click="showDialog = false" />
        <Button
          label="Mark as given"
          variant="solid"
          :loading="assignTshirt.loading"
          @click="assignTshirt.fetch()"
        />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { Button, call, createResource, Dialog } from 'frappe-ui'
import { inject } from 'vue'

import { showError } from '@/helpers/utils'

const props = defineProps({
  attendee: { type: Object, default: null },
})

const emit = defineEmits(['updated'])
const route = inject('route')
const showDialog = defineModel({ type: Boolean, default: false })

const assignTshirt = createResource({
  url: 'fossunited.api.checkins.assign_tshirt',
  makeParams: () => ({
    event_id: route.params.id,
    attendee: { name: props.attendee.name },
  }),
  onSuccess(attendee) {
    showDialog.value = false
    emit('updated', attendee)
  },
  async onError(err) {
    showError(err, 'Could not mark the T-shirt as given')
    // Another volunteer may have given it since this page loaded
    const attendee = await call('fossunited.api.checkins.get_attendee_by_ticket', {
      event_id: route.params.id,
      ticket_id: props.attendee.name,
    }).catch(() => null)
    if (!attendee) return
    if (attendee.tshirt_delivered) showDialog.value = false
    emit('updated', attendee)
  },
})
</script>
