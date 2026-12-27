<template>
  <div class="flex flex-col gap-2">
    <div class="flex items-center gap-1">
      <span class="text-xs-medium uppercase tracking-wide text-ink-gray-5">Assign Reviewers</span>
      <Tooltip
        text="Assigning a reviewer sends them an email notification. Use only to notify reviewers to review this proposal."
        side="right"
      >
        <a
          href="https://docs.fossunited.org/event-cfp#assign-reviewers-to-a-proposal"
          target="_blank"
          rel="noopener noreferrer"
          class="leading-none text-ink-gray-4 hover:text-ink-gray-6"
        >
          <IconHelpCircle class="h-3.5 w-3.5" />
        </a>
      </Tooltip>
    </div>
    <div class="flex items-start gap-2">
      <MultiSelect
        :model-value="selectedIds"
        :options="reviewerOptions"
        placeholder="Select reviewers..."
        class="flex-1"
        @update:selected-options="(opts) => (selectedOptions = opts)"
      >
        <template #item-prefix="{ item }">
          <Avatar :image="item.user_image" :label="item.label" size="xs" class="mr-1.5" />
        </template>
      </MultiSelect>
      <Button
        label="Save"
        size="sm"
        variant="solid"
        :loading="saveResource.loading"
        @click="saveAssignments"
      />
    </div>
  </div>
</template>

<script setup>
import { IconHelpCircle } from '@tabler/icons-vue'
import { createResource, MultiSelect, Avatar, Button, Tooltip } from 'frappe-ui'
import { ref, computed, watch } from 'vue'
import { toast } from 'vue-sonner'

import { showError } from '@/helpers/utils'

const props = defineProps({
  submissionId: { type: String, required: true },
  eventId: { type: String, required: true },
})

const emit = defineEmits(['reviewers:updated'])

const reviewers = createResource({
  url: 'fossunited.api.cfp.get_cfp_reviewers',
  params: { event_id: props.eventId },
  auto: true,
})

const currentAssignments = createResource({
  url: 'fossunited.api.cfp.get_submission_reviewer_assignments',
  makeParams() {
    return { submission_name: props.submissionId }
  },
  auto: true,
})

const selectedOptions = ref([])
// selectedOptions (the full option objects) is the source of truth, kept
// in sync via @update:selected-options; selectedIds is a derived,
// read-only view for MultiSelect's modelValue.
const selectedIds = computed(() => selectedOptions.value.map((option) => option.value))

watch([() => currentAssignments.data, () => reviewers.data], ([assignments, reviewerList]) => {
  if (!assignments || !reviewerList) return
  selectedOptions.value = reviewerList
    .filter((r) => assignments.includes(r.user))
    .map((r) => ({ label: r.full_name, value: r.user, user_image: r.user_image }))
})

watch(
  () => props.submissionId,
  () => {
    selectedOptions.value = []
    currentAssignments.reload()
  },
)

const reviewerOptions = computed(() =>
  (reviewers.data || []).map((r) => ({
    label: r.full_name,
    value: r.user,
    user_image: r.user_image,
  })),
)

const saveResource = createResource({
  url: 'fossunited.api.cfp.set_submission_reviewers',
  onSuccess() {
    toast.success('Reviewers updated')
    currentAssignments.reload()
    emit('reviewers:updated', {
      id: props.submissionId,
      users: selectedOptions.value.map((o) => ({
        user: o.value,
        full_name: o.label,
        user_image: o.user_image,
      })),
    })
  },
  onError(err) {
    showError(err, 'Failed to update reviewers')
  },
})

function saveAssignments() {
  const newSet = new Set(selectedOptions.value.map((o) => o.value))
  const removed = (currentAssignments.data || []).filter((u) => !newSet.has(u))

  if (removed.length > 0) {
    const names = removed
      .map((u) => reviewers.data?.find((r) => r.user === u)?.full_name || u)
      .join(', ')
    const ok = window.confirm(
      `Remove ${removed.length} reviewer${removed.length > 1 ? 's' : ''}: ${names}?\n\nThey will no longer see this proposal as assigned to them.`,
    )
    if (!ok) return
  }

  saveResource.submit({
    submission_name: props.submissionId,
    reviewer_users: selectedOptions.value.map((o) => o.value),
  })
}
</script>
