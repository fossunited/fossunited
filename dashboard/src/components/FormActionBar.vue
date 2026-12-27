<template>
  <Transition name="slide-up">
    <div
      v-if="hasChanges"
      class="fixed bottom-0 left-0 right-0 z-50 border-t border-outline-gray-1 bg-surface-base p-4 shadow-lg"
      style="height: 56px"
    >
      <div
        class="mx-auto grid max-w-7xl grid-cols-[1fr_auto_auto] items-center gap-3 md:grid-cols-3 md:gap-4"
      >
        <div class="text-sm text-ink-gray-5">
          <span class="font-medium">Unsaved changes</span>
        </div>
        <Button
          variant="subtle"
          size="md"
          class="md:h-11 md:w-full"
          label="Cancel"
          @click="handleCancel"
        />
        <Button
          variant="solid"
          size="md"
          class="md:h-11 md:w-full"
          label="Save Changes"
          :loading="isSaving"
          @click="handleSave"
        />
      </div>
    </div>
  </Transition>
</template>

<script setup>
import { Button } from 'frappe-ui'
import { ref, computed, watch, nextTick } from 'vue'
import { toast } from 'vue-sonner'

import { showError } from '@/helpers/utils'

const props = defineProps({
  documentResource: {
    type: Object,
    required: true,
  },
  isSaving: {
    type: Boolean,
    default: false,
  },
  fieldsToWatch: {
    type: Array,
    default: null,
  },
})

const emit = defineEmits(['save', 'cancel'])

const originalData = ref(null)

// Capture baseline only once when doc first becomes available.
watch(
  () => props.documentResource.doc,
  async (newDoc) => {
    if (newDoc && originalData.value === null) {
      await nextTick()
      originalData.value = JSON.parse(JSON.stringify(props.documentResource.doc))
    }
  },
  { immediate: true },
)

// Reset baseline after save completes (isSaving true → false)
watch(
  () => props.isSaving,
  async (saving, wasSaving) => {
    if (wasSaving && !saving && props.documentResource.doc) {
      await nextTick()
      originalData.value = JSON.parse(JSON.stringify(props.documentResource.doc))
    }
  },
)

const hasChanges = computed(() => {
  if (!props.documentResource.doc || !originalData.value) return false
  const fieldsToCheck = props.fieldsToWatch || Object.keys(originalData.value)
  return fieldsToCheck.some(
    (key) =>
      JSON.stringify(props.documentResource.doc[key]) !== JSON.stringify(originalData.value[key]),
  )
})

const handleSave = () => {
  emit('save')
}

const handleCancel = () => {
  props.documentResource
    .reload()
    .then(async () => {
      await nextTick()
      originalData.value = JSON.parse(JSON.stringify(props.documentResource.doc))
      toast.info('Changes discarded')
      emit('cancel')
    })
    .catch((error) => {
      showError(error, 'Failed to discard changes')
    })
}
</script>

<style scoped>
.slide-up-enter-active,
.slide-up-leave-active {
  transition:
    transform 0.3s ease,
    opacity 0.3s ease;
}

.slide-up-enter-from {
  transform: translateY(100%);
  opacity: 0;
}

.slide-up-leave-to {
  transform: translateY(100%);
  opacity: 0;
}

.slide-up-enter-to,
.slide-up-leave-from {
  transform: translateY(0);
  opacity: 1;
}
</style>
