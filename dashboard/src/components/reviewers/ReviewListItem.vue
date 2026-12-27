<template>
  <div
    class="flex w-full flex-col gap-2 border-b border-outline-gray-4 p-4 first:border-t hover:cursor-pointer hover:bg-surface-gray-1"
    @click="router.push({ name: 'ReviewPage', params: { id: event.event } })"
  >
    <div class="mb-2 flex flex-col gap-1">
      <div class="flex gap-2 text-sm uppercase">
        <span v-if="event.chapter_name">{{ event.chapter_name }}</span>
        <span>
          {{ event.chapter_name ? '-' : '' }} {{ dayjs(event.start_date).format('D MMM YYYY') }}
        </span>
      </div>
      <h4 class="text-md-semibold">{{ event.event_name }}</h4>
    </div>
    <div class="flex flex-col justify-between gap-2 md:flex-row">
      <div class="flex flex-col gap-2 divide-gray-300 font-medium md:flex-row md:divide-x-2">
        <span class="text-sm text-ink-gray-8">Submissions: {{ event.submission_count }}</span>
        <span class="text-sm text-ink-green-6 md:pl-2">Reviewed: {{ event.reviewed_count }}</span>
        <span class="text-sm text-orange-800 md:pl-2"
          >Pending Review: {{ event.not_reviewed_count }}</span
        >
      </div>
    </div>
  </div>
</template>
<script setup>
import dayjs from 'dayjs'
import { useRouter } from 'vue-router'
const router = useRouter()

defineProps({
  event: {
    type: Object,
    required: true,
  },
})
</script>
