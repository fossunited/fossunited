<template>
  <Header />
  <div v-if="hackathon.data" class="flex w-full items-center justify-center p-4">
    <div class="w-full max-w-screen-xl">
      <Button
        variant="ghost"
        :icon-left="IconArrowLeft"
        label="Go Back"
        class="mb-2 mt-4"
        @click="
          router.push({
            name: 'MyHackathonTeam',
          })
        "
      />
      <HackathonHeader :hackathon="hackathon" :show-banner="false" />
      <hr class="my-6" />
      <div v-if="inSelectProjectType" class="grid grid-cols-1 gap-5 pt-6 md:grid-cols-2 md:p-0">
        <div
          class="flex w-full flex-col items-center justify-center gap-4 md:h-40"
          :class="
            hackathon.data.enable_oss_contributon_projects
              ? 'sm:col-span-1 md:border-r-2'
              : 'md:col-span-2'
          "
        >
          <button
            class="w-3/4 cursor-pointer border-2 border-outline-gray-7 bg-surface-base px-4 py-2 text-center font-semibold uppercase transition-colors hover:bg-surface-gray-10 hover:text-ink-base md:w-fit"
            @click="
              () => {
                inSelectProjectType = false
                inCreateProject = true
              }
            "
          >
            Create Project
          </button>
          <p class="text-center text-base leading-normal">Create and work on your own project.</p>
        </div>
        <div
          v-if="hackathon.data.enable_oss_contributon_projects"
          class="w-full text-center font-medium md:hidden"
        >
          OR
        </div>
        <div
          v-if="hackathon.data.enable_oss_contributon_projects"
          class="flex w-full flex-col items-center justify-center gap-4 md:h-40"
        >
          <Badge
            v-if="hackathon.data.is_contribution_project_coming_soon"
            label="Coming Soon!"
            size="lg"
            theme="gray"
          />
          <button
            class="w-3/4 cursor-pointer border-2 border-outline-gray-7 bg-surface-base px-4 py-2 text-center font-semibold uppercase transition-colors hover:bg-surface-gray-10 hover:text-ink-base md:w-fit"
            :class="
              hackathon.data.is_contribution_project_coming_soon
                ? 'border-outline-gray-4 text-ink-gray-4 hover:cursor-not-allowed hover:bg-surface-base hover:text-ink-gray-4'
                : ''
            "
            :disabled="hackathon.data.is_contribution_project_coming_soon"
            @click="
              () => {
                inSelectProjectType = false
                inContribute = true
                project.is_contribution_project = 1
              }
            "
          >
            Contribute
          </button>
          <p
            v-if="
              hackathon.data.is_contribution_project_coming_soon &&
              hackathon.data.contribution_coming_soon_description
            "
            class="text-center text-sm leading-normal"
          >
            {{ hackathon.data.contribution_coming_soon_description }}
          </p>
          <p class="text-center text-base leading-normal">
            Contribute to open-source projects.<br />
            It can be any open-source projects or our partner projects.
          </p>
        </div>
      </div>

      <!-- FOR NEW PROJECTS -->
      <div v-if="inCreateProject">
        <Button
          variant="ghost"
          label="Go Back"
          :icon-left="IconArrowLeft"
          @click="
            () => {
              inCreateProject = false
              inSelectProjectType = true
            }
          "
        />
        <div class="prose mb-3 mt-5">
          <h3>Create Project</h3>
        </div>
      </div>

      <!-- FOR CONTRIBUTION PROJECTS -->
      <div v-if="inContribute">
        <Button
          variant="ghost"
          label="Go Back"
          :icon-left="IconArrowLeft"
          @click="
            () => {
              inContribute = false
              inSelectProjectType = true
              project.is_contribution_project = 0
              project.is_partner_project = false
            }
          "
        />
        <div
          class="my-4 grid grid-cols-1 gap-4"
          :class="
            hackathon.data.has_partner_projects && hackathon.data.partner_project_guidelines
              ? 'md:grid-cols-2'
              : ''
          "
        >
          <div
            v-if="hackathon.data.contribution_project_guidelines"
            class="w-full rounded-4 bg-surface-gray-1 p-4 text-ink-gray-8"
          >
            <h3 class="text-md-semibold">Contribution Guidelines</h3>
            <div
              class="prose leading-normal"
              v-html="markdownToHTML(hackathon.data.contribution_project_guidelines || '')"
            ></div>
          </div>
          <div
            v-if="hackathon.data.partner_project_guidelines && hackathon.data.has_partner_projects"
            class="w-full rounded-4 bg-surface-blue-1 p-4 text-ink-blue-6"
          >
            <h3 class="text-md-semibold">Partner Project Guidelines</h3>
            <div
              class="prose leading-normal text-ink-blue-6"
              v-html="markdownToHTML(hackathon.data.partner_project_guidelines || '')"
            ></div>
          </div>
        </div>
        <div v-if="hackathon.data.has_partner_projects">
          <div class="prose my-2 flex flex-col gap-1">
            <h4>Partner Project</h4>
            <p></p>
          </div>
          <FormControl
            v-model="project.is_partner_project"
            type="checkbox"
            label="Contributing to a partner project."
          />
          <div v-if="project.is_partner_project" class="flex flex-col gap-2">
            <div class="mt-4 text-base">Select Partner Project</div>
            <DocsInfo
              v-if="partner_projects.data.length <= 3"
              message="Note: More Partner projects will be added shortly"
              docs-url="/fosshack/partner-projects"
              docs-label=""
            />

            <RadioGroup
              v-model="project.partner_project"
              class="my-2 grid grid-cols-2 gap-2 md:grid-cols-3"
            >
              <RadioGroupOption
                v-for="partner_project in partner_projects.data"
                :key="partner_project.id"
                v-slot="{ checked }"
                as="template"
                :value="partner_project.name"
                @click="
                  () => {
                    project.repo_link = partner_project.repo_link
                  }
                "
              >
                <div
                  :class="[checked ? 'border-gray-700 bg-surface-gray-1' : 'bg-surface-base']"
                  class="relative flex cursor-pointer rounded-1 border p-4 transition-[border] focus:outline-none"
                >
                  <div class="flex w-full items-center justify-between">
                    <div class="flex flex-col items-start gap-2">
                      <img
                        :src="partner_project.logo"
                        :alt="
                          partner_project.project_name
                            ? partner_project.project_name + ' logo'
                            : 'Partner project logo'
                        "
                        class="h-8"
                      />
                      <RadioGroupLabel as="p" class="text-base-medium">
                        {{ partner_project.project_name }}
                      </RadioGroupLabel>
                      <div class="text-sm">
                        {{ partner_project.about }}
                      </div>
                      <a
                        :href="partner_project.repo_link"
                        class="mt-3 flex items-center gap-1 text-center text-xs text-ink-gray-5 hover:text-ink-gray-8"
                        target="_blank"
                      >
                        <IconBrandGithub class="w-4" />
                        <span> Repo Link </span>
                      </a>
                    </div>
                  </div>
                </div>
              </RadioGroupOption>
            </RadioGroup>
          </div>
          <div class="prose mb-3 mt-5">
            <h4>Additional Details</h4>
          </div>
        </div>
      </div>

      <!-- CREAT PROJECT FORM -->
      <div v-if="inCreateProject || inContribute">
        <div class="my-4 flex flex-col gap-4 md:grid md:grid-cols-2">
          <FormControl v-model="project.title" label="Title &ast;" type="text" />
          <FormControl
            v-model="project.short_description"
            type="text"
            label="Short Description &ast;"
            description="One line description of this project."
          />
          <FormControl
            v-model="project.repo_link"
            label="Repository Link &ast;"
            :disabled="project.is_partner_project"
          />
          <FormControl
            v-model="project.demo_link"
            label="Demo Link"
            description="Demo link for the project. Can be a URL to a video demo, hosted app/website link etc. This can be added later."
          />
          <div class="col-span-2 flex flex-col gap-2">
            <div class="text-xs text-ink-gray-5">Project Description &ast;</div>
            <TextEditor
              :placeholder="'Write a detailed description of your project'"
              :model-value="project.description"
              @update:model-value="($event) => (project.description = $event)"
            />
          </div>
        </div>
        <ErrorMessage :message="errorMessage" class="my-4" />
        <div class="mb-8 flex flex-row-reverse">
          <Button
            label="Create Project"
            theme="green"
            variant="solid"
            class="w-full md:w-2/5"
            size="md"
            :loading="createProject.loading"
            :disabled="createProject.loading"
            @click="handleCreateProject"
          />
        </div>
      </div>
    </div>
  </div>
</template>
<script setup>
import { RadioGroup, RadioGroupLabel, RadioGroupOption } from '@headlessui/vue'
import { IconBrandGithub, IconArrowLeft } from '@tabler/icons-vue'
import { createResource, FormControl, ErrorMessage, createListResource, Badge } from 'frappe-ui'
import { onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { toast } from 'vue-sonner'

import DocsInfo from '@/components/DocsInfo.vue'
import HackathonHeader from '@/components/hackathon/HackathonParticipantHeader.vue'
import Header from '@/components/Header.vue'
import TextEditor from '@/components/ui/TextEditor.vue'
import { markdownToHTML } from '@/helpers/markdown'

const route = useRoute()
const router = useRouter()

const inSelectProjectType = ref(true)
const inCreateProject = ref(false)
const inContribute = ref(false)

const project = reactive({
  hackathon: '',
  team: '',
  title: '',
  repo_link: '',
  demo_link: '',
  short_description: '',
  description: '',
  is_contribution_project: 0,
  is_partner_project: false,
  partner_project: '',
})

const partner_projects = createListResource({
  doctype: 'FOSS Hackathon Partner Project',
  pageLength: 999,
  fields: ['*'],
})

const hackathon = createResource({
  url: 'fossunited.api.hackathon.get_hackathon_from_permalink',
  params: {
    permalink: route.params.permalink,
  },
  auto: true,
  onSuccess(data) {
    project.hackathon = data.name
    partner_projects.update({
      filters: {
        hackathon: data.name,
      },
    })
    partner_projects.fetch()
  },
})

onMounted(() => {
  const params = new URLSearchParams(window.location.search)
  project.team = params.get('team')
})

watch(
  () => project.is_partner_project,
  (value) => {
    if (!value) {
      project.partner_project = ''
      project.repo_link = ''
    }
  },
)

const errorMessage = ref('')

const validateCreateProject = () => {
  let errors = []

  if (!project.title) {
    errors.push('Title is required')
  }
  if (!project.short_description) {
    errors.push('Write a short description')
  }
  if (!project.description) {
    errors.push('Project description is required')
  }
  if (!project.repo_link) {
    errors.push('Repository link is required')
  }
  if (project.repo_link && !project.repo_link.startsWith('https://')) {
    errors.push('Enter a valid repo link starting with https://')
  }
  if (project.demo_link && !project.demo_link.startsWith('https://')) {
    errors.push('Enter a valid demo link starting with https://')
  }

  return errors
}

const createProject = createResource({
  url: 'fossunited.api.hackathon.create_project',
  makeParams() {
    return {
      hackathon: project.hackathon,
      team: project.team,
      project: project,
    }
  },
  onSuccess(data) {
    createResource({
      url: 'frappe.client.set_value',
      makeParams() {
        return {
          doctype: 'FOSS Hackathon Team',
          name: route.query.team,
          fieldname: 'project',
          value: data.name,
        }
      },
      auto: true,
    })
    router.push({
      name: 'MyHackathonTeam',
    })
  },
  onError(error) {
    showError(error, `Failed to create project`)
  },
})

const handleCreateProject = () => {
  if (createProject.loading) return
  const errors = validateCreateProject()
  if (errors.length) {
    errorMessage.value = errors.join(', ')
    return
  } else {
    errorMessage.value = ''
  }
  createProject.fetch()
}
</script>
