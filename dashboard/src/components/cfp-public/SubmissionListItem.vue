<script setup>
import { Badge, Avatar } from 'frappe-ui'
import { computed } from 'vue'

import ProposalBadgeGroup from '@/components/reviewers/ProposalBadgeGroup.vue'
import { statusIndicatorColor } from '@/helpers/cfp'
import { getStatusBadgeTheme } from '@/helpers/reviewer'

const props = defineProps({
  submission: {
    type: Object,
    required: true,
  },
})

const speakerNames = computed(() =>
  (props.submission._speaker || []).map((s) => s.full_name).join(', '),
)

const accessibleLabel = computed(() => {
  const s = props.submission
  return [
    s.talk_title,
    s.session_type,
    speakerNames.value && `by ${speakerNames.value}`,
    `Status: ${s.status}`,
  ]
    .filter(Boolean)
    .join('. ')
})
</script>
<template>
  <a
    :href="`/${submission.route}`"
    target="_blank"
    rel="noopener noreferrer"
    :aria-label="accessibleLabel"
    class="flex h-fit gap-3 rounded-4 border bg-surface-base p-2 transition-colors duration-200 ease-in-out hover:border-outline-gray-4 md:p-6"
  >
    <!-- Status colour bar -->
    <div
      class="w-1 shrink-0 self-stretch rounded-full"
      :class="'bg-' + statusIndicatorColor(submission.status)"
      aria-hidden="true"
    />

    <div class="flex min-w-0 flex-1 flex-col gap-2" aria-hidden="true">
      <Badge
        :label="submission.session_type"
        class="w-fit shrink-0 rounded-1 font-medium uppercase"
      />

      <h4 class="text-base-medium leading-snug md:text-md">{{ submission.talk_title }}</h4>

      <div v-if="submission._speaker" class="mt-1 flex flex-wrap gap-x-4 gap-y-2">
        <div
          v-for="speaker in submission._speaker"
          :key="speaker.full_name"
          class="flex min-w-0 items-center gap-1.5 text-sm text-ink-gray-6"
        >
          <Avatar :image="speaker.photo" :label="speaker.full_name" size="xs" class="shrink-0" />
          <span class="truncate max-w-[120px] sm:max-w-none">{{ speaker.full_name }}</span>
        </div>
      </div>

      <div class="mt-1 flex items-center justify-end">
        <Badge
          class="rounded-1 font-medium uppercase"
          :label="submission.status"
          :theme="getStatusBadgeTheme(submission.status)"
        />
      </div>
    </div>
  </a>
</template>
