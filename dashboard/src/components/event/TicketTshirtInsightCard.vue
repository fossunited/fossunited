<template>
  <Dialog v-model:open="showDialog" title="T-shirt Details" size="xl">
    <div class="flex flex-col gap-4">
      <Select v-model="selectedGroup" label="Show" :options="groups" />
      <p v-if="loading" class="text-sm text-ink-gray-6" role="status">Updating counts...</p>
      <p v-else-if="failed" class="text-sm text-ink-red-8" role="alert">
        Could not update the counts, so they may be out of date.
      </p>
      <table class="w-full table-fixed text-center text-base">
        <thead class="bg-surface-gray-1 text-xs uppercase text-ink-gray-6">
          <tr>
            <th class="border p-2" scope="col">Size</th>
            <th class="border p-2" scope="col">Total</th>
            <th class="border p-2" scope="col">Given out</th>
            <th class="border p-2" scope="col">Pending</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in summary.sizes" :key="row.size">
            <th class="border p-2 font-normal" scope="row">{{ row.size }}</th>
            <td class="border p-2">{{ row.total }}</td>
            <td class="border p-2">{{ row.delivered }}</td>
            <td class="border p-2">{{ row.pending }}</td>
          </tr>
          <tr class="text-base-semibold">
            <th class="border p-2" scope="row">Total</th>
            <td class="border p-2">{{ summary.total }}</td>
            <td class="border p-2">{{ summary.delivered }}</td>
            <td class="border p-2">{{ summary.pending }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </Dialog>
  <div class="flex w-full flex-col rounded-1 border p-4">
    <div class="text-sm-semibold flex items-center gap-2 uppercase">
      <IconShirtFilled class="h-5 w-5" aria-hidden="true" />
      <span>T-shirts</span>
    </div>
    <div class="mt-6 flex items-end justify-between gap-2">
      <div>
        <div class="text-md-bold">{{ overall.total }}</div>
        <div class="text-sm text-ink-gray-6">
          {{ overall.delivered }} given out, {{ overall.pending }} pending
        </div>
      </div>
      <Button class="w-fit" label="View Details" @click="openDetails" />
    </div>
  </div>
</template>

<script setup>
import { IconShirtFilled } from '@tabler/icons-vue'
import { Button, Dialog, Select } from 'frappe-ui'
import { computed, ref, watch } from 'vue'

import { getTshirtGroups, summarizeTshirts } from '@/helpers/tshirts'

const props = defineProps({
  counts: {
    type: Array,
    required: true,
  },
  loading: {
    type: Boolean,
    default: false,
  },
  failed: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits(['refresh'])

const showDialog = ref(false)
const selectedGroup = ref('all')

const groups = computed(() => getTshirtGroups(props.counts))
const overall = computed(() => summarizeTshirts(props.counts))
const summary = computed(() =>
  summarizeTshirts(groups.value.find((group) => group.value === selectedGroup.value)?.rows || []),
)

// The selected tier can be gone after the counts are updated
watch(groups, (newGroups) => {
  if (!newGroups.some((group) => group.value === selectedGroup.value)) selectedGroup.value = 'all'
})

// T-shirts are given out while this page is open, so get the latest counts
const openDetails = () => {
  emit('refresh')
  showDialog.value = true
}
</script>
