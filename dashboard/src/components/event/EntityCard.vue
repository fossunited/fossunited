<template>
  <Dialog
    v-model:open="showConfirmation"
    class="z-50"
    :title="`Remove ${label}?`"
    :message="`Are you sure you want to remove ${label.toLowerCase()} - ${item[nameKey]}?`"
    :icon="IconAlertTriangle"
    theme="amber"
    :actions="[
      { label: 'Cancel', onClick: () => (showConfirmation = false) },
      { label: 'Remove', theme: 'red', onClick: handleDelete },
    ]"
  />
  <div class="flex flex-col items-center gap-2 rounded-4 border p-4">
    <div class="relative w-full">
      <div v-if="editable" class="absolute right-0 top-0 z-10 flex flex-row-reverse gap-2">
        <Button :icon="IconTrash" theme="red" @click="showConfirmation = true" />
        <Button :icon="IconEdit" @click="emit('edit')" />
      </div>
      <img
        :src="item[imageKey]"
        class="mx-auto h-20 w-auto object-contain px-5"
        :alt="item[nameKey] || 'Image preview'"
      />
    </div>
    <h4 class="text-md-medium">{{ item[nameKey] }}</h4>
    <slot />
  </div>
</template>

<script setup>
import { IconTrash, IconEdit, IconAlertTriangle } from '@tabler/icons-vue'
import { Dialog } from 'frappe-ui'
import { inject, ref } from 'vue'
import { toast } from 'vue-sonner'

import { showError } from '@/helpers/utils'

const props = defineProps({
  item: { type: Object, required: true },
  imageKey: { type: String, required: true },
  nameKey: { type: String, required: true },
  eventField: { type: String, required: true },
  label: { type: String, required: true },
  editable: { type: Boolean, default: true },
})

const emit = defineEmits(['edit', 'reload:event'])

const showConfirmation = ref(false)
const event = inject('event')

const handleDelete = () => {
  toast.info(`Removing ${props.label.toLowerCase()}...`)
  event.setValue
    .submit({
      [props.eventField]: event.doc[props.eventField].filter((s) => s.name !== props.item.name),
    })
    .then(() => {
      toast.info(`${props.label} removed successfully`)
      emit('reload:event')
      showConfirmation.value = false
    })
    .catch((err) => {
      showError(err, `Failed to remove ${props.label.toLowerCase()}`)
    })
}
</script>
