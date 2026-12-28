<template>
  <Header :sticky="false" />

  <div
    v-if="event.data && schedule.data"
    class="min-h-screen w-full bg-surface-gray-2 dark:bg-surface-gray-1"
  >
    <!-- ── Non-sticky: Event header ──────────────────────────────────────── -->
    <div class="mx-auto max-w-[840px] px-3 pb-2 pt-4 sm:px-4">
      <Breadcrumb :items="breadcrumb_items" />
      <EventHeader :event="event.data" class="mt-3 border-b border-outline-gray-3 pb-4" />
      <!-- Organiser note, rendered from the event's Markdown Editor field. -->
      <div
        v-if="sanitizedDesc"
        class="schedule-note mt-3 rounded-6 border border-outline-gray-3 bg-surface-gray-1 px-4 py-3 text-sm leading-relaxed text-ink-gray-7 dark:bg-surface-gray-2 dark:text-ink-gray-8"
        v-html="sanitizedDesc"
      />
    </div>

    <p
      v-if="!hasSchedule"
      class="mx-auto max-w-[840px] px-3 py-12 text-center text-base text-ink-gray-7 sm:px-4 dark:text-ink-gray-8"
    >
      The schedule is not available yet. Please check back later.
    </p>

    <template v-else>
      <!-- Sticky navigation. It slides out of sight on scroll down and back on scroll up -->
      <div
        ref="navEl"
        class="sticky top-0 z-40 bg-surface-gray-2 transition-transform duration-300 ease-in-out motion-reduce:transition-none dark:bg-surface-gray-1"
        :class="{ '-translate-y-full': !navVisible }"
        @focusin="navVisible = true"
      >
        <div class="mx-auto max-w-[840px] px-3 pt-2 sm:px-4 sm:pt-3">
          <div
            class="flex flex-col gap-2 rounded-7 border border-outline-gray-3 bg-surface-base p-2 shadow-sm dark:bg-surface-gray-2"
          >
            <!-- Row 1: Day selector + View switch -->
            <div class="flex items-center gap-2">
              <div
                class="scrollbar-none flex min-w-0 flex-1 overflow-hidden overflow-x-auto rounded-6 border border-outline-gray-3"
                role="group"
                aria-label="Select event day"
              >
                <button
                  v-for="(date, index) in eventDays"
                  :key="date"
                  type="button"
                  :aria-pressed="selectedDay === date"
                  :aria-label="`Day ${index + 1}, ${formatFullDate(date)}`"
                  class="flex h-[44px] min-w-[64px] flex-1 flex-col items-center justify-center border-r border-outline-gray-3 transition-colors last:border-r-0 focus:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-outline-gray-7 sm:h-[48px] sm:min-w-[72px]"
                  :class="selectedDay === date ? SEG_ON : SEG_OFF"
                  @click="selectedDay = date"
                >
                  <span
                    class="text-[10px] font-semibold uppercase leading-none tracking-wide sm:text-xs"
                  >
                    Day {{ index + 1 }}
                  </span>
                  <span class="mt-0.5 text-[9px] leading-none sm:text-[10px]">
                    {{ formatDateLabel(date) }}
                  </span>
                </button>
              </div>
              <!-- Toggle buttons -->
              <div
                class="flex shrink-0 overflow-hidden rounded-6 border border-outline-gray-3"
                role="group"
                aria-label="Schedule view"
              >
                <button
                  v-for="option in viewOptions"
                  :key="option.value"
                  type="button"
                  :aria-pressed="view === option.value"
                  :aria-label="option.label + ' view'"
                  class="text-xs-semibold flex h-8 items-center gap-1.5 border-r border-outline-gray-3 px-2.5 uppercase tracking-wide transition-colors last:border-r-0 focus:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-outline-gray-7"
                  :class="view === option.value ? SEG_ON : SEG_OFF"
                  @click="view = option.value"
                >
                  <component :is="option.icon" class="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span class="hidden sm:inline">{{ option.label }}</span>
                </button>
              </div>
            </div>
            <!-- Row 2: Search + Download -->
            <div class="flex items-center gap-2">
              <div class="relative min-w-0 flex-1">
                <IconSearch
                  class="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-ink-gray-7 dark:text-ink-gray-8"
                  aria-hidden="true"
                />
                <input
                  v-model="searchQuery"
                  type="search"
                  aria-label="Search sessions"
                  placeholder="Search sessions..."
                  autocomplete="off"
                  autocapitalize="off"
                  spellcheck="false"
                  class="h-8 w-full rounded-6 border border-outline-gray-3 bg-surface-gray-1 pl-8 pr-3 text-xs text-ink-gray-9 transition-colors placeholder:text-ink-gray-7 focus:border-outline-gray-4 focus:outline-none focus-visible:ring-2 focus-visible:ring-outline-gray-7 dark:bg-surface-gray-3 dark:placeholder:text-ink-gray-8"
                />
              </div>
              <ScheduleDownload
                :schedule="schedule.data"
                :event="event.data"
                :hall-order="hallOrder"
              />
            </div>
            <!-- All | Live | Mine. Only rendered once there is something to switch to -->
            <div
              v-if="modes.length > 1 && !isSearching"
              class="flex overflow-hidden rounded-6 border border-outline-gray-3"
              role="group"
              aria-label="Filter sessions"
            >
              <button
                v-for="m in modes"
                :key="m.id"
                type="button"
                :aria-pressed="mode === m.id"
                class="flex h-8 flex-1 items-center justify-center gap-1.5 border-r border-outline-gray-3 text-[10px] font-semibold uppercase tracking-wide transition-colors last:border-r-0 focus:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-outline-gray-7"
                :class="mode === m.id ? SEG_ON : SEG_OFF"
                @click="mode = m.id"
              >
                <span
                  v-if="m.id === 'live'"
                  class="h-1.5 w-1.5 animate-pulse rounded-full bg-current motion-reduce:animate-none"
                  aria-hidden="true"
                />
                {{ m.label }}
                <span v-if="m.count" class="font-normal">{{ m.count }}</span>
              </button>
            </div>

            <!--
            Row 4: Halls (list view only). One boxy group like the day selector,
            but wrapping so every hall is visible. The 1px gaps over a tinted
            container draw the dividers, which is what makes a joined group
            survive a wrap -- border-r alone cannot rule between two rows.

            min-h rather than a fixed height, and no truncate: a name too long
            for the row wraps inside its own button instead of being cut off.
          -->
            <div
              v-if="view === 'list' && !isSearching && !narrowed && halls.length > 0"
              class="flex flex-wrap gap-px overflow-hidden rounded-6 border border-outline-gray-3 bg-surface-gray-4"
              role="group"
              aria-label="Select hall"
            >
              <button
                v-for="hall in halls"
                :key="hall"
                type="button"
                :aria-pressed="selectedHall === hall"
                class="text-xs-semibold flex min-h-[44px] flex-1 items-center justify-center px-4 py-1.5 text-center uppercase leading-tight tracking-wide transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-outline-gray-7"
                :class="
                  selectedHall === hall
                    ? SEG_ON
                    : `bg-surface-base dark:bg-surface-gray-2 ${SEG_OFF}`
                "
                @click="selectedHall = hall"
              >
                {{ hall }}
              </button>
            </div>
          </div>
        </div>
        <!-- Fade shadow -->
        <div
          class="pointer-events-none h-2 bg-gradient-to-b from-surface-gray-2 to-transparent dark:from-surface-gray-1"
        />
      </div>

      <!-- ── Main content ──────────────────────────────────────────────────── -->
      <!--
      Live and Mine: one flat cross-hall list each, the same SessionCard the
      search results use, with the hall shown on the card instead of picked
      from a selector.
    -->
      <div v-if="narrowed && !isSearching" class="mx-auto w-full max-w-[840px] px-3 pb-12 sm:px-4">
        <SearchSession
          :schedule="schedule.data"
          :filter="narrowed.filter"
          :label="narrowed.title"
          :empty-text="narrowed.empty"
        />
      </div>

      <template v-else-if="!isSearching">
        <!-- List view -->
        <div v-if="view === 'list'" class="mx-auto w-full max-w-[840px] px-3 pb-12 sm:px-4">
          <HallDayView :sessions="selectedHallSessions" />
        </div>
        <!-- Timeline view: expands to full viewport width if halls exceed 840px -->
        <div v-else class="w-full px-3 pb-12 sm:px-4">
          <AllDayGridView :schedule="selectedDaySchedule" :halls="halls" />
        </div>
      </template>
      <div v-if="isSearching" class="mx-auto w-full max-w-[840px] px-3 pb-12 sm:px-4">
        <SearchSession :schedule="schedule.data" :query="searchQuery" />
      </div>
    </template>
  </div>

  <!-- Loading state -->
  <div v-else class="flex min-h-[400px] items-center justify-center">
    <LoadingText text="Loading schedule..." class="text-ink-gray-7 dark:text-ink-gray-8" />
  </div>
</template>

<script setup>
import { IconTimelineEventText, IconAlignLeft, IconSearch } from '@tabler/icons-vue'
import dayjs from 'dayjs'
import DOMPurify from 'dompurify'
import { createResource, LoadingText, usePageMeta } from 'frappe-ui'
import { ref, computed, watch, provide, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'

import Breadcrumb from '@/components/Breadcrumb.vue'
import EventHeader from '@/components/common/EventHeader.vue'
import Header from '@/components/Header.vue'
import AllDayGridView from '@/components/schedule/AllDayGridView.vue'
import HallDayView from '@/components/schedule/HallDayView.vue'
import ScheduleDownload from '@/components/schedule/ScheduleDownload.vue'
import SearchSession from '@/components/schedule/SearchSession.vue'
import { isSessionLive } from '@/helpers/date'
import { markdownToHTML } from '@/helpers/markdown'

const route = useRoute()

const eventDays = ref([])
const hasSchedule = computed(() => Object.keys(schedule.data || {}).length > 0)
const selectedDay = ref(null)
const selectedHall = ref(null)
const view = ref('list') // 'list' | 'allday'
const searchQuery = ref('')
const isSearching = computed(() => searchQuery.value.trim().length > 0)

// ── All | Live now
const countMatching = (predicate) =>
  Object.values(schedule.data ?? {})
    .flatMap((day) => Object.values(day).flat())
    .filter(predicate).length

const NARROWED = {
  live: {
    label: 'Live Now',
    title: 'Live Now',
    empty: 'Nothing running right now.',
    filter: isSessionLive,
    count: () => countMatching(isSessionLive),
  },
}

const mode = ref('all')

const modes = computed(() => [
  { id: 'all', label: 'All' },
  ...Object.entries(NARROWED)
    .map(([id, m]) => ({ ...m, id, count: m.count() }))
    .filter((m) => m.count),
])

// Null on All, and falls back to it the moment the active option stops existing
// -- the last live session ending mid-view.
const narrowed = computed(() => modes.value.find((m) => m.id === mode.value && m.filter))

// Days, view switch and All/Live/Mine are the same segmented control, so they
// share one pair of state classes rather than three copies of each.
const SEG_ON = 'bg-surface-gray-10 text-ink-base'
const SEG_OFF =
  'text-ink-gray-7 dark:text-ink-gray-8 hover:bg-surface-gray-2 dark:hover:bg-surface-gray-3'

const viewOptions = [
  { value: 'list', label: 'List', icon: IconAlignLeft },
  { value: 'allday', label: 'Timeline', icon: IconTimelineEventText },
]

// ── Scroll-reveal nav ─────────────────────────────────────────────────────
const SCROLL_DELTA_MIN = 6 // px — swallows iOS rubber-band and trackpad jitter

const navEl = ref(null)
const navVisible = ref(true)
let lastScrollY = 0
let scrollQueued = false

function readScroll() {
  scrollQueued = false
  const y = Math.max(0, window.scrollY)
  const delta = y - lastScrollY

  // Leave lastScrollY untouched below the threshold so slow scrolls still accumulate.
  if (Math.abs(delta) < SCROLL_DELTA_MIN) return

  /*
   * Hide only once the nav has actually reached the top and stuck. Until then it
   * still occupies its slot in normal flow, so translating it away leaves a hole
   * exactly its own height -- which is the blank space that showed up on a short
   * scroll. offsetTop is a layout value, so neither the sticky offset nor the
   * transform skews it, and reading it live keeps up with the event header being
   * collapsed or the viewport being resized.
   */
  const stickPoint = navEl.value?.offsetTop ?? 0

  if (delta > 0 && y > stickPoint) navVisible.value = false
  else if (delta < 0) navVisible.value = true
  lastScrollY = y
}

function onScroll() {
  if (scrollQueued) return
  scrollQueued = true
  requestAnimationFrame(readScroll)
}

onMounted(() => {
  lastScrollY = Math.max(0, window.scrollY)
  window.addEventListener('scroll', onScroll, { passive: true })
})

onUnmounted(() => window.removeEventListener('scroll', onScroll))

function formatDateLabel(isoDate) {
  return dayjs(isoDate).format('D MMM')
}

function formatFullDate(isoDate) {
  return dayjs(isoDate).format('dddd, D MMMM YYYY')
}

// Data fetching
const event = createResource({
  url: 'fossunited.api.dashboard.get_event',
  makeParams() {
    return { name: route.params.route, by_route: true }
  },
  auto: true,
  onSuccess() {
    schedule.fetch()
  },
})

provide('event', event)

const schedule = createResource({
  url: 'fossunited.api.schedule.get_event_schedule',
  makeParams() {
    return { event_id: event.data.name }
  },
  loading: true,
  onSuccess(data) {
    eventDays.value = Object.keys(data)
    const today = dayjs().format('YYYY-MM-DD')
    selectedDay.value = eventDays.value.includes(today) ? today : eventDays.value[0]
  },
})

// Derived data

const selectedDaySchedule = computed(() => {
  if (!selectedDay.value || !schedule.data) return {}
  return schedule.data[selectedDay.value] || {}
})

/**
 * Hall order is the organiser's: the line order of the event's `hall_options`
 * field. Never sorted. Parsed once here and handed to everything that renders a
 * hall list, so the page and the download dialog cannot disagree.
 */
const hallOrder = computed(() =>
  (event.data?.hall_options || '')
    .split('\n')
    .map((hall) => hall.trim())
    .filter(Boolean),
)

/**
 * Halls in the selected day, in the organiser's order. Halls `hall_options` does
 * not mention keep the schedule's own order and come last, so a session in an
 * unlisted hall is never dropped. With no `hall_options` set, schedule order stands.
 */
const halls = computed(() => {
  const present = Object.keys(selectedDaySchedule.value)
  // No hall_options: busiest hall first, so the main track leads instead of
  // whichever hall happened to open earliest.
  if (!hallOrder.value.length) {
    const day = selectedDaySchedule.value
    return present.slice().sort((a, b) => day[b].length - day[a].length)
  }

  const configuredSet = new Set(hallOrder.value)
  return [
    ...hallOrder.value.filter((hall) => present.includes(hall)),
    ...present.filter((hall) => !configuredSet.has(hall)),
  ]
})

watch(
  halls,
  (newHalls) => {
    if (newHalls.length > 0 && (!selectedHall.value || !newHalls.includes(selectedHall.value))) {
      selectedHall.value = newHalls[0]
    }
  },
  { immediate: true },
)

const selectedHallSessions = computed(() => {
  if (!selectedHall.value || !selectedDaySchedule.value) return []
  return selectedDaySchedule.value[selectedHall.value] || []
})

// schedule_page_description is a Markdown Editor field. marked does not
// sanitise -- it passes inline HTML straight through -- so DOMPurify is doing
// real work here, not belt-and-braces.
const sanitizedDesc = computed(() => {
  const markdown = event.data?.schedule_page_description
  return markdown ? DOMPurify.sanitize(markdownToHTML(markdown)) : ''
})

const breadcrumb_items = computed(() => {
  if (!event.data) return []
  return [
    {
      label: event.data.event_name,
      link: event.data.has_external_webpage
        ? event.data.external_event_url
        : window.location.origin + '/' + event.data.route,
    },
    { label: 'Schedule' },
  ]
})

usePageMeta(() => ({
  title: event.data ? `${event.data.event_name} – Schedule` : 'Schedule',
}))
</script>

<style scoped>
.schedule-note :deep(> *:first-child) {
  margin-top: 0;
}
.schedule-note :deep(> *:last-child) {
  margin-bottom: 0;
}
.schedule-note :deep(p),
.schedule-note :deep(ul),
.schedule-note :deep(ol) {
  margin: 0 0 0.5rem;
}
.schedule-note :deep(ul),
.schedule-note :deep(ol) {
  padding-left: 1.25rem;
}
.schedule-note :deep(ul) {
  list-style: disc;
}
.schedule-note :deep(ol) {
  list-style: decimal;
}
.schedule-note :deep(li) {
  margin-bottom: 0.125rem;
}
.schedule-note :deep(h1),
.schedule-note :deep(h2),
.schedule-note :deep(h3),
.schedule-note :deep(h4) {
  margin: 0.75rem 0 0.25rem;
  font-size: 0.875rem;
  font-weight: 600;
  color: rgb(var(--ink-gray-9));
}
.schedule-note :deep(strong) {
  font-weight: 600;
  color: rgb(var(--ink-gray-9));
}
/* Underlined, not colour-only: colour alone as the link cue fails WCAG 1.4.1. */
.schedule-note :deep(a) {
  color: rgb(var(--ink-gray-9));
  text-decoration: underline;
}
.schedule-note :deep(a:hover) {
  text-decoration-thickness: 2px;
}
.schedule-note :deep(code) {
  padding: 0.0625rem 0.25rem;
  border-radius: 0.25rem;
  background-color: rgb(var(--surface-gray-3));
  color: rgb(var(--ink-gray-9));
  font-size: 0.8125rem;
}
.schedule-note :deep(pre) {
  margin: 0 0 0.5rem;
  padding: 0.5rem 0.75rem;
  overflow-x: auto;
  border-radius: 0.375rem;
  background-color: rgb(var(--surface-gray-3));
}
.schedule-note :deep(pre code) {
  padding: 0;
  background: none;
}
.schedule-note :deep(hr) {
  margin: 0.75rem 0;
  border-color: rgb(var(--outline-gray-3));
}
.schedule-note :deep(blockquote) {
  margin: 0 0 0.5rem;
  padding-left: 0.75rem;
  border-left: 2px solid rgb(var(--outline-gray-3));
}

.scrollbar-none {
  scrollbar-width: none;
}
.scrollbar-none::-webkit-scrollbar {
  display: none;
}
</style>
