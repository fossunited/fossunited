<template>
  <div class="flex flex-col gap-1.5">
    <div class="flex items-center justify-between gap-2">
      <FormLabel v-if="label" :label="label" />
      <div
        class="flex shrink-0 overflow-hidden rounded-5 border border-outline-gray-2"
        role="tablist"
        :aria-label="label ? `${label} view` : 'Editor view'"
      >
        <button
          type="button"
          role="tab"
          :aria-selected="mode === 'write'"
          class="text-xs-medium px-2.5 py-1 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-outline-gray-7"
          :class="
            mode === 'write'
              ? 'bg-surface-gray-3 text-ink-gray-9'
              : 'text-ink-gray-5 hover:text-ink-gray-7'
          "
          @click="mode = 'write'"
        >
          Write
        </button>
        <button
          type="button"
          role="tab"
          :aria-selected="mode === 'preview'"
          class="text-xs-medium border-l border-outline-gray-2 px-2.5 py-1 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-outline-gray-7"
          :class="
            mode === 'preview'
              ? 'bg-surface-gray-3 text-ink-gray-9'
              : 'text-ink-gray-5 hover:text-ink-gray-7'
          "
          @click="mode = 'preview'"
        >
          Preview
        </button>
      </div>
    </div>

    <Textarea
      v-if="mode === 'write'"
      v-model="model"
      :size="size"
      :disabled="disabled"
      variant="subtle"
      :rows="rows"
      :placeholder="placeholder"
    />
    <div
      v-else
      class="prose prose-sm max-w-full overflow-auto rounded-4 border border-outline-gray-2 bg-surface-gray-1 p-2.5 dark:prose-invert dark:bg-surface-gray-2"
      :style="{ minHeight: `${rows * 1.5}rem` }"
    >
      <div v-if="renderedHtml" v-html="renderedHtml" />
      <p v-else class="m-0 italic text-ink-gray-4">Nothing to preview yet.</p>
    </div>

    <p v-if="description" class="text-xs text-ink-gray-5">{{ description }}</p>
  </div>
</template>

<script setup>
import DOMPurify from 'dompurify'
import { FormLabel, Textarea } from 'frappe-ui'
import { ref, computed } from 'vue'

import { markdownToHTML } from '@/helpers/markdown'

const props = defineProps({
  label: { type: String, default: '' },
  description: { type: String, default: '' },
  placeholder: { type: String, default: '' },
  size: { type: String, default: 'md' },
  rows: { type: Number, default: 8 },
  // "markdown" runs marked + sanitize; "html" sanitizes the raw input as-is
  // (it's already HTML, converting it through the markdown parser would mangle tags).
  format: { type: String, default: 'markdown' },
  disabled: { type: Boolean, default: false },
})

const model = defineModel({ type: String, default: '' })

const mode = ref('write')

// Same render path the public schedule page uses to display this markdown --
// keeps the preview honest about what readers will actually see.
const renderedHtml = computed(() => {
  if (!model.value?.trim()) return ''
  const html = props.format === 'html' ? model.value : markdownToHTML(model.value)
  return DOMPurify.sanitize(html)
})
</script>
