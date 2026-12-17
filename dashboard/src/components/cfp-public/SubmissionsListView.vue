<script setup>
import { IconSearch, IconDownload, IconX } from '@tabler/icons-vue'
import { useStorage } from '@vueuse/core'
import { createResource, FormControl, LoadingText, Select } from 'frappe-ui'
import { watch, ref, computed, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'

import Filter from '@/components/ui/Filter.vue'
import { filterSubmissions } from '@/helpers/cfp'
import { matchesQuery, tokenizeQuery } from '@/helpers/search'

import SubmissionsList from './SubmissionsList.vue'

const route = useRoute()

const SORT_OPTIONS = [
  { label: 'Newest', value: 'creation_desc' },
  { label: 'Oldest', value: 'creation_asc' },
  { label: 'Latest Updated', value: 'modified_desc' },
  { label: 'Title A–Z', value: 'title_asc' },
  { label: 'Title Z–A', value: 'title_desc' },
]
const SUPPORTED_SORT_VALUES = new Set(SORT_OPTIONS.map((o) => o.value))

const filters = useStorage(`submission-filters:${route.params.route}`, {})
const sortBy = useStorage(`submission-sort:${route.params.route}`, 'creation_desc')
if (!SUPPORTED_SORT_VALUES.has(sortBy.value)) {
  sortBy.value = 'creation_desc'
}
const searchTitle = ref('')
const debouncedSearch = ref([])

const props = defineProps({
  eventId: { type: String, required: true },
  statusFilter: { type: String, default: '' },
})

const filteredStatus = ref(props.statusFilter)

const submissions = createResource({
  url: 'fossunited.api.proposal.get_event_proposals',
  params: {
    event: props.eventId,
  },
  auto: true,
  transform(response) {
    // Handle both array and object responses
    let proposals = []

    if (Array.isArray(response)) {
      proposals = response
    } else if (response && Array.isArray(response.proposals)) {
      proposals = response.proposals
    }

    // Store metadata
    submissions.customQuestions = Array.isArray(response?.custom_questions)
      ? response.custom_questions
      : []
    submissions.eventRoute = response?.event_route || ''
    submissions.eventName = response?.event_name || 'submissions'

    // Create a deep copy to avoid reference issues
    submissions.originalData = JSON.parse(JSON.stringify(proposals))

    return proposals
  },
  onSuccess(data) {
    if (filters.value && Object.keys(filters.value).length > 0) {
      submissions.data = filterSubmissions(data, filters.value)
    }
  },
})

const filterFields = createResource({
  url: 'fossunited.api.proposal.get_public_proposal_filters',
  auto: true,
  makeParams() {
    return {
      event: props.eventId,
    }
  },
})

const statusOptions = computed(() => {
  const data = filterFields.data
  if (!data || !Array.isArray(data)) return []

  const statusField = data.find((field) => field.fieldname === 'status')
  if (!statusField) return []

  const options = [
    { label: 'All', value: '' },
    ...statusField.options.split('\n').map((option) => ({
      label: option,
      value: option,
    })),
  ]

  return options
})

const totalCount = computed(() => submissions.originalData?.length ?? 0)

const hasActiveFilters = computed(
  () => searchTitle.value || filteredStatus.value || Object.keys(filters.value).length > 0,
)

function clearAll() {
  searchTitle.value = ''
  filteredStatus.value = ''
  filters.value = {}
}

function sortResult(arr, sort) {
  const sorted = [...arr]
  switch (sort) {
    case 'creation_asc':
      return sorted.sort((a, b) => new Date(a.creation) - new Date(b.creation))
    case 'title_asc':
      return sorted.sort((a, b) =>
        (a.talk_title ?? '').trim().localeCompare((b.talk_title ?? '').trim()),
      )
    case 'title_desc':
      return sorted.sort((a, b) =>
        (b.talk_title ?? '').trim().localeCompare((a.talk_title ?? '').trim()),
      )
    case 'modified_desc':
      return sorted.sort((a, b) => new Date(b.modified) - new Date(a.modified))
    case 'creation_desc':
    default:
      return sorted.sort((a, b) => new Date(b.creation) - new Date(a.creation))
  }
}

const filteredSubmissions = computed(() => {
  const search = debouncedSearch.value
  const status = filteredStatus.value

  let result = []
  if (Array.isArray(submissions.originalData)) {
    result = [...submissions.originalData]
  } else {
    return []
  }

  // Apply custom filters
  if (filters.value && Object.keys(filters.value).length > 0) {
    result = filterSubmissions(result, filters.value)
  }

  // Apply status filter
  if (status) {
    result = result.filter((item) => item.status === status)
  }

  // Apply search filter
  if (search.length) {
    result = result.filter((item) => {
      const { talk_title, speaker_name, speakers, _speaker, session_type, session_categories } =
        item
      const speakerList = speakers ?? _speaker ?? []

      return matchesQuery(
        [
          talk_title,
          session_categories,
          session_type,
          speaker_name,
          speakerList.map((s) => [s?.full_name, s?.organization]),
        ],
        search,
      )
    })
  }

  return sortResult(result, sortBy.value)
})

function escapeCsv(value) {
  if (value == null) return ''
  const str = String(value)
  if (/["\n,]/.test(str)) {
    return `"${str.replace(/"/g, '""')}"`
  }
  return str
}

function downloadCSV() {
  const customQuestions = submissions.customQuestions || []
  const eventRoute = submissions.eventRoute || ''
  const eventName = submissions.eventName || 'submissions'
  const baseUrl = window.location.origin

  const headers = [
    'timestamp',
    'track',
    'session_title',
    'speaker',
    'review_status',
    'link',
    ...customQuestions.map((q) => q.question),
  ]

  let csv = headers.map(escapeCsv).join(',') + '\n'

  const list = submissions.data || []

  list.forEach((p) => {
    const row = [
      p.creation || '',
      p.session_type || '',
      p.talk_title || '',
      p._speaker?.[0]?.full_name || '',
      p.status || '',
      `${baseUrl}/${eventRoute}/cfp/${p.name}`,
      ...customQuestions.map((q) => {
        const value = p[`custom_question_${q.idx}`]
        return value !== undefined && value !== null ? value : ''
      }),
    ]

    csv += row.map(escapeCsv).join(',') + '\n'
  })

  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.setAttribute('download', `${eventName}-submissions.csv`)
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}

watch(
  () => props.statusFilter,
  (newVal) => {
    filteredStatus.value = newVal
  },
)

let searchTimer = null
watch(searchTitle, (val) => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    debouncedSearch.value = tokenizeQuery(val)
  }, 200)
})
onUnmounted(() => clearTimeout(searchTimer))

watch(filteredSubmissions, (val) => {
  submissions.data = val
})
</script>

<template>
  <Suspense>
    <div class="mb-12 flex w-full flex-col gap-4">
      <FormControl v-model="searchTitle" label="Search" variant="outline" icon-left="search">
        <template #suffix>
          <IconSearch class="w-4" aria-hidden="true" />
        </template>
      </FormControl>
      <div class="flex flex-wrap items-center gap-2">
        <Select
          v-model="filteredStatus"
          :options="statusOptions"
          aria-label="Filter by status"
          class="shrink-0"
        />
        <Select
          v-model="sortBy"
          :options="SORT_OPTIONS"
          aria-label="Sort proposals"
          class="shrink-0"
        />
        <Filter v-if="filterFields.data" v-model="filters" :docfields="filterFields.data" />
        <button
          v-if="hasActiveFilters"
          class="flex shrink-0 items-center gap-1 text-sm text-ink-gray-5 hover:text-ink-gray-9"
          @click="clearAll"
        >
          <IconX class="h-3.5 w-3.5" aria-hidden="true" />
          <span>Clear filters</span>
        </button>
        <button
          class="ml-auto flex shrink-0 items-center rounded-4 bg-surface-gray-10 px-3 py-2 text-sm text-ink-base hover:bg-surface-gray-9"
          aria-label="Download list as CSV"
          @click="downloadCSV"
        >
          <IconDownload class="mr-1 h-4 w-4" aria-hidden="true" />
          <span aria-hidden="true">CSV</span>
        </button>
      </div>
      <p
        v-if="submissions.originalData"
        class="text-sm text-ink-gray-5"
        role="status"
        aria-live="polite"
      >
        Showing {{ filteredSubmissions.length }} of {{ totalCount }} proposals
      </p>
      <SubmissionsList
        v-if="submissions.data && submissions.data.length > 0"
        v-model="submissions.data"
      />
      <div
        v-if="submissions.data?.length === 0"
        class="flex w-full items-center justify-center text-base text-ink-gray-5"
        role="status"
        aria-live="polite"
      >
        No proposals found
      </div>
    </div>
  </Suspense>
  <LoadingText v-if="submissions.loading" class="h-5 w-5 self-center" />
</template>
