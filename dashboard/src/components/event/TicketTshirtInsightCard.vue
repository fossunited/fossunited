<template>
  <Dialog
    v-model:open="showDialog"
    class="z-50"
    title="Sold T-shirt Details"
    role="dialog"
    aria-modal="true"
    aria-labelledby="dialog-title"
  >
    <div class="text-sm">
      <h2 id="dialog-title" class="sr-only">Sold T-shirt Details</h2>
      <p class="mb-2">T-shirts sold for this event.</p>
    </div>
    <table class="w-3/4 table-fixed text-center" role="table" aria-describedby="dialog-title">
      <thead class="bg-surface-gray-1 text-xs uppercase text-ink-gray-6">
        <tr role="row">
          <th class="border p-2" role="columnheader" scope="col">Size</th>
          <th class="border p-2" role="columnheader" scope="col">Quantity</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="(quantity, size) in sortedTshirtSizes" :key="size" role="row">
          <td class="border p-2 text-base" role="cell">{{ size }}</td>
          <td class="border p-2 text-base" role="cell">{{ quantity }}</td>
        </tr>
        <tr role="row">
          <td class="text-base-semibold p-2" role="rowheader">Total</td>
          <td class="text-base-semibold p-2" role="cell">{{ insight.tshirts_sold }}</td>
        </tr>
      </tbody>
    </table>
  </Dialog>
  <div class="flex w-full flex-col rounded-1 border p-4">
    <div class="text-sm-semibold flex items-center gap-2 uppercase">
      <IconShirtFilled class="h-5 w-5" aria-hidden="true" />
      <span> T-shirts Sold </span>
    </div>
    <div class="mt-6 flex items-end justify-between gap-2">
      <div class="prose">
        <h2 id="total-tshirts" class="text-md-bold">{{ insight.tshirts_sold }}</h2>
      </div>
      <Button
        class="w-fit"
        label="View Details"
        @click="showDialog = true"
        aria-labelledby="dialog-title"
      />
    </div>
  </div>
</template>

<script setup>
import { IconShirtFilled } from '@tabler/icons-vue'
import { Dialog } from 'frappe-ui'
import { computed, defineProps, ref } from 'vue'

const showDialog = ref(false)

const props = defineProps({
  insight: {
    type: Object,
    required: true,
  },
})

const SIZE_ORDER = ['XS', 'S', 'M', 'L', 'XL', '2XL', '3XL']

const sortedTshirtSizes = computed(() => {
  const counts = props.insight.tshirt_size_count || {}
  return Object.fromEntries(
    Object.entries(counts).sort(
      ([a], [b]) =>
        (SIZE_ORDER.indexOf(a) === -1 ? 99 : SIZE_ORDER.indexOf(a)) -
        (SIZE_ORDER.indexOf(b) === -1 ? 99 : SIZE_ORDER.indexOf(b)),
    ),
  )
})
</script>
