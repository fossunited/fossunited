<template>
  <li
    class="flex flex-col gap-3 rounded-6 border border-outline-gray-2 p-4 md:flex-row md:items-center md:gap-4"
  >
    <div class="min-w-0 md:flex-1">
      <p class="text-base-semibold break-words text-ink-gray-9">{{ attendee.full_name }}</p>
      <p class="mt-1 text-sm text-ink-gray-6">
        <span class="font-mono">{{ attendee.name }}</span>
        <template v-if="attendee.tier"> · {{ attendee.tier }}</template>
      </p>
    </div>

    <div class="flex flex-col items-start gap-2 md:flex-1">
      <Badge v-if="todayCheckin" theme="green" size="lg">
        <IconChecks class="h-4 w-4" aria-hidden="true" />
        Checked in at {{ dayjs(todayCheckin.check_in_time).format('h:mm A') }}
      </Badge>
      <Badge v-else theme="gray" size="lg">Not checked in today</Badge>
      <p v-if="todayCheckin?.checked_in_by" class="text-sm text-ink-gray-6">
        by {{ todayCheckin.checked_in_by }}
      </p>
      <p v-if="earlierDays" class="text-sm text-ink-gray-6">Earlier: {{ earlierDays }}</p>
    </div>

    <p class="flex items-center gap-1 text-sm text-ink-gray-7 md:w-40">
      <IconShirt class="h-4 w-4 shrink-0" aria-hidden="true" />
      {{ tshirtLabel }}
    </p>

    <div class="grid auto-cols-fr grid-flow-col gap-2 md:flex md:w-56 md:justify-end">
      <Button
        v-if="tshirtPending"
        class="!h-10 md:!h-7"
        variant="outline"
        :aria-label="`Give T-shirt to ${attendee.full_name}`"
        @click="$emit('give-tshirt')"
      >
        Give T-shirt
      </Button>
      <Button
        v-if="todayCheckin"
        class="!h-10 md:!h-7"
        :aria-label="`Manage ${attendee.full_name}`"
        @click="$emit('manage')"
      >
        Manage
      </Button>
      <Button
        v-else
        class="!h-10 md:!h-7"
        variant="solid"
        :aria-label="`Check in ${attendee.full_name}`"
        @click="$emit('check-in')"
      >
        Check in
      </Button>
    </div>
  </li>
</template>

<script setup>
import { IconChecks, IconShirt } from '@tabler/icons-vue'
import { Badge, Button } from 'frappe-ui'
import { computed } from 'vue'

import dayjs from '@/helpers/date'

const props = defineProps({
  attendee: { type: Object, required: true },
})

defineEmits(['check-in', 'manage', 'give-tshirt'])

const todayCheckin = computed(() =>
  props.attendee.checkin_data.find((c) => dayjs(c.check_in_time).isToday()),
)

const earlierDays = computed(() =>
  props.attendee.checkin_data
    .filter((c) => c !== todayCheckin.value)
    .map((c) => dayjs(c.check_in_time).format('D MMM'))
    .join(', '),
)

const tshirtPending = computed(
  () => Boolean(props.attendee.wants_tshirt) && !props.attendee.tshirt_delivered,
)

const tshirtLabel = computed(() => {
  if (!props.attendee.wants_tshirt) return 'No T-shirt'
  const size = props.attendee.tshirt_size || 'size unknown'
  return `${size}, ${props.attendee.tshirt_delivered ? 'given' : 'not given'}`
})
</script>
