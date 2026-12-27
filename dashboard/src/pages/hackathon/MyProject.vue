<template>
  <Header />
  <Dialog
    v-model:open="showConfirmationDialog"
    class="z-50"
    title="Confirm Project Deletion"
    message="Are you sure you want to delete this project?"
    :actions="[
      {
        label: 'Cancel',
        theme: 'gray',
        variant: 'subtle',
        onClick: () => {
          showConfirmationDialog = false
        },
      },
      {
        label: 'Delete',
        theme: 'red',
        variant: 'solid',
        onClick: () => {
          deleteProject.fetch()
        },
      },
    ]"
  />
  <div v-if="project.data" class="flex w-full items-center justify-center p-4">
    <div class="w-full max-w-screen-xl">
      <Button
        variant="ghost"
        :icon-left="IconArrowLeft"
        label="Go Back"
        class="mb-2 mt-4"
        @click="
          $router.push({
            name: 'MyHackathonTeam',
          })
        "
      />

      <!-- Breadcrumbs -->
      <div class="my-6 flex flex-wrap items-center gap-2 text-base uppercase">
        <span class="font-semibold">My Hackathons</span>
        <svg
          xmlns="http://www.w3.org/2000/svg"
          fill="none"
          viewBox="0 0 24 24"
          stroke-width="2"
          stroke="currentColor"
          class="h-4 w-4"
        >
          <path stroke-linecap="round" stroke-linejoin="round" d="m8.25 4.5 7.5 7.5-7.5 7.5" />
        </svg>
        <span class="font-semibold">{{ hackathon.data.hackathon_name }}</span>
        <svg
          xmlns="http://www.w3.org/2000/svg"
          fill="none"
          viewBox="0 0 24 24"
          stroke-width="2"
          stroke="currentColor"
          class="h-4 w-4"
        >
          <path stroke-linecap="round" stroke-linejoin="round" d="m8.25 4.5 7.5 7.5-7.5 7.5" />
        </svg>
        <span>My Project</span>
      </div>

      <HackathonHeader :hackathon="hackathon" :show-banner="false" />

      <!-- Hackathon ended read-only notice -->
      <div
        v-if="isHackathonEnded"
        class="my-4 rounded-5 border border-outline-amber-3 bg-surface-amber-1 px-4 py-3 text-sm text-ink-gray-7"
      >
        This hackathon has ended. The project is now read-only. You may await for results:
        <a href="https://fossunited.org/fosshack/results">fosshack/results</a>
      </div>

      <!-- Project Name & Edit -->
      <div v-if="inNameEdit && !isHackathonEnded" class="mb-4 flex flex-col gap-2">
        <div class="flex w-full flex-col justify-between gap-4 md:flex-row md:items-center">
          <input
            v-model="newProjectName"
            type="text"
            class="text-4xl-bold rounded-5 border border-outline-gray-2 bg-surface-gray-2 px-3 py-2 text-ink-gray-9 placeholder-ink-gray-4 transition-colors focus:border-outline-gray-4 focus:outline-none active:outline-none"
          />
          <div class="grid w-full grid-cols-2 gap-2 md:w-auto">
            <Button
              label="Discard"
              @click="
                () => {
                  newProjectName = project.data.title
                  inNameEdit = false
                  errorMessage = ''
                }
              "
            />
            <Button variant="solid" theme="green" label="Update" @click="handleTitleUpdate" />
          </div>
        </div>
        <ErrorMessage :message="errorMessage" />
      </div>
      <div v-else class="items-top prose mt-4 flex gap-4">
        <h2>{{ project.data.title }}</h2>
        <Button v-if="!isHackathonEnded" :icon="IconEdit" @click="inNameEdit = true" />
      </div>

      <!-- Tabs -->
      <TabsRoot v-model="activeTab" :default-value="tabs[0].value">
        <TabsList class="relative flex shrink-0 border-b border-outline-gray-2">
          <TabsIndicator
            class="absolute bottom-0 left-0 h-[2px] w-[--radix-tabs-indicator-size] translate-x-[--radix-tabs-indicator-position] rounded-full px-8 transition-[width,transform] duration-300"
          >
            <div class="h-full w-full bg-surface-gray-10" />
          </TabsIndicator>
          <TabsTrigger
            v-for="tab in visibleTabs"
            :key="tab.value"
            :value="tab.value"
            class="mx-2 flex cursor-pointer select-none items-center justify-center rounded-tl-5 bg-surface-base px-4 pb-2 text-base leading-none outline-none transition-colors duration-200"
            :class="{
              'border-b border-outline-gray-7 font-medium text-ink-gray-8':
                activeTab === tab.value,
              'text-ink-gray-5 hover:border-b hover:border-outline-gray-3 hover:text-ink-gray-8':
                activeTab !== tab.value,
            }"
            >{{ tab.label }}</TabsTrigger
          >
        </TabsList>
        <TabsContent v-for="tab in visibleTabs" :key="tab.value" :value="tab.value" class="p-4">
          <div v-if="tab.value === 'details'">
            <HackathonProjectDetail :project="project" :is-hackathon-ended="isHackathonEnded" />
          </div>
          <div v-else-if="tab.value === 'issues'">
            <HackathonProjectIssue
              :project="project"
              :is-hackathon-ended="isHackathonEnded"
              @fetch-project="project.fetch()"
            />
          </div>
          <div v-else-if="tab.value === 'manage'">
            <HackathonProjectManage @delete-project="showConfirmationDialog = true" />
          </div>
        </TabsContent>
      </TabsRoot>
    </div>
  </div>
  <div v-if="project.loading" class="flex h-screen w-full items-center justify-center">
    <LoadingIndicator class="w-8" />
  </div>
</template>
<script setup>
import { IconArrowLeft, IconEdit } from '@tabler/icons-vue'
import { createResource, LoadingIndicator, Dialog, ErrorMessage } from 'frappe-ui'
import { TabsContent, TabsIndicator, TabsList, TabsRoot, TabsTrigger } from 'reka-ui'
import { inject, ref, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { toast } from 'vue-sonner'

import HackathonHeader from '@/components/hackathon/HackathonParticipantHeader.vue'
import HackathonProjectDetail from '@/components/hackathon/HackathonProjectDetails.vue'
import HackathonProjectIssue from '@/components/hackathon/HackathonProjectIssue.vue'
import HackathonProjectManage from '@/components/hackathon/HackathonProjectManage.vue'
import Header from '@/components/Header.vue'
import { showError } from '@/helpers/utils'

const route = useRoute()
const router = useRouter()
const session = inject('$session')
const showConfirmationDialog = ref(false)

const tabs = [
  {
    label: 'Details',
    value: 'details',
  },
  {
    label: 'Issues & PRs',
    value: 'issues',
  },
  {
    label: 'Manage',
    value: 'manage',
  },
]
const activeTab = ref(tabs[0].value)

const project = createResource({
  url: 'fossunited.api.hackathon.get_project_by_email',
  onSuccess(data) {
    newProjectName.value = data.title
  },
  transform(data) {
    return data
  },
})

const hackathon = createResource({
  url: 'fossunited.api.hackathon.get_hackathon_from_permalink',
  params: {
    permalink: route.params.permalink,
  },
  auto: true,
  onSuccess(data) {
    project.update({
      params: {
        hackathon: data.name,
        email: session.user,
      },
    })
    project.fetch()
  },
})

const isHackathonEnded = computed(() => {
  if (!hackathon.data) return false
  return new Date(hackathon.data.end_date) < new Date()
})

const visibleTabs = computed(() =>
  isHackathonEnded.value ? tabs.filter((t) => t.value !== 'manage') : tabs,
)

const newProjectName = ref('')
const inNameEdit = ref(false)

const errorMessage = ref('')

const deleteProject = createResource({
  url: 'fossunited.api.hackathon.delete_project',
  makeParams() {
    return {
      hackathon: hackathon.data.name,
      team: project.data.team,
    }
  },
  onSuccess(data) {
    toast.success('Project deleted successfully')
    router.replace(`/hack/${route.params.permalink}`)
  },
  onError(error) {
    showError(error, 'Failed to delete project')
  },
})

const handleTitleUpdate = () => {
  if (!newProjectName.value) {
    errorMessage.value = 'Project name cannot be empty'
    return
  } else {
    errorMessage.value = ''
  }
  updateProjectName.fetch()
}

const updateProjectName = createResource({
  url: 'frappe.client.set_value',
  makeParams() {
    return {
      doctype: 'FOSS Hackathon Project',
      name: project.data.name,
      fieldname: 'title',
      value: newProjectName.value,
    }
  },
  onSuccess(data) {
    inNameEdit.value = false
    project.fetch()
    toast.success('Project name updated')
  },
  onError(error) {
    showError(error, 'Failed to update project name')
  },
})
</script>
