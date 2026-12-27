<template>
  <Header />
  <Dialog
    v-model:open="show_dialog"
    class="z-50"
    :title="dialog_content.title"
    :message="dialog_content.message"
  />
  <div class="flex w-full justify-center">
    <div v-if="hackathon.data" class="container p-8">
      <div class="mb-10 flex items-center gap-2">
        <a :href="redirectToHackathon" class="text-base-semibold hover:underline">{{
          hackathon.data.hackathon_name
        }}</a>
        <IconChevronRight class="w-5" />
        <span class="text-base">Register</span>
      </div>
      <img
        v-if="hackathon.data.hackathon_logo"
        :src="hackathon.data.hackathon_logo"
        :alt="
          hackathon.data.hackathon_name
            ? `Logo of ${hackathon.data.hackathon_name}`
            : 'Hackathon logo'
        "
        class="mb-4 h-12"
      />
      <h1 class="text-4xl-medium">
        Register For
        <span class="font-bold">{{ hackathon.data.hackathon_name }}</span>
      </h1>
      <div class="mt-2" v-html="hackathon.data.registration_description"></div>
      <hr class="my-4" />

      <!-- DETAILS -->
      <div class="w-full">
        <h3 class="text-md-semibold">Details</h3>
        <div class="my-3 grid grid-cols-1 gap-4 md:grid-cols-2">
          <FormControl
            v-model="participant.full_name"
            type="text"
            label="Full Name &ast;"
            placeholder="John Doe"
          />
          <FormControl
            v-model="participant.email"
            type="email"
            label="Email &ast;"
            placeholder="john@fossunited.org"
            :disabled="true"
            class="bg-surface-gray-1"
          />
          <FormControl v-model="participant.is_student" type="checkbox" label="I am a student" />
          <FormControl
            v-model="participant.organization"
            type="text"
            label="Organization / Institute &ast;"
          />
        </div>
        <div class="mt-6">
          <h5 class="text-base-medium text-ink-gray-8">Link your Git Profile &ast;</h5>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-2">
          <FormControl
            v-model="participant.git_profile"
            type="url"
            placeholder="https://github.com/username"
            class="mt-2"
          >
          </FormControl>
        </div>
        <div v-if="localhost.data" class="mt-6">
          <h5 class="text-base-medium text-ink-gray-8">How will you participate?</h5>
          <RadioGroup
            v-model="selected_attendance"
            class="my-3 grid gap-2 sm:grid-cols-3 lg:grid-cols-5"
          >
            <RadioGroupOption
              v-for="option in attend_option"
              :key="option.value"
              v-slot="{ checked }"
              as="template"
              :value="option"
            >
              <div
                :class="[checked ? 'border-gray-700 bg-surface-gray-1' : 'bg-surface-base']"
                class="relative flex cursor-pointer rounded-1 border px-5 py-3 transition-[border] hover:border-outline-gray-4 focus:outline-none"
              >
                <div class="flex w-full items-center justify-center">
                  <div class="flex flex-col items-center gap-2">
                    <IconWorld v-if="option.title == 'Virtually'" class="h-6 w-6" />
                    <IconMapPinCode v-else class="h-6 w-6" />
                    <div class="text-sm">
                      <RadioGroupLabel as="p" class="font-medium">
                        {{ option.title }}
                      </RadioGroupLabel>
                    </div>
                  </div>
                </div>
              </div>
            </RadioGroupOption>
          </RadioGroup>
          <div v-if="selected_attendance.value == 1" class="grid grid-cols-1 md:grid-cols-2">
            <FormControl
              v-model="participant.localhost"
              type="select"
              label="Select Location &ast;"
              placeholder="-- Select In-Person Venue --"
              :options="
                localhost.data.map((item) => ({
                  label: `${item.city} - ${item.localhost_name}`,
                  value: item.name,
                }))
              "
            />
          </div>

          <div
            class="my-4 flex w-full flex-col items-center gap-3 rounded-1 bg-surface-amber-1 p-4 text-sm text-ink-amber-6 outline-dashed outline-2 sm:flex-row"
          >
            <IconAlertCircle class="h-6 w-6 shrink-0 stroke-yellow-700" />
            <p class="text-center leading-normal sm:text-left">
              Please note that attendance at offline venues is limited by seat availability. Our
              team will review your application to attend the hackathon.<br />
              If there are not enough seats available, your application to attend in person may be
              <b>declined</b>, and you may need to participate remotely.
            </p>
          </div>
        </div>
      </div>
      <ErrorMessage v-if="errorsMessage" class="m-2 mt-5" :message="errorsMessage" />
      <div class="mt-6 flex flex-row-reverse">
        <Button
          variant="solid"
          theme="green"
          class="w-full font-medium md:w-2/5"
          label="Register"
          :loading="registerForHackathon.loading"
          :disabled="registerForHackathon.loading"
          @click="handleRegistration"
        />
      </div>
    </div>
    <div v-else class="flex h-screen w-full justify-center align-middle">
      <LoadingIndicator class="w-8" />
    </div>
  </div>
</template>
<script setup>
import { RadioGroup, RadioGroupLabel, RadioGroupOption } from '@headlessui/vue'
import { IconAlertCircle, IconChevronRight, IconMapPinCode, IconWorld } from '@tabler/icons-vue'
import {
  createResource,
  usePageMeta,
  LoadingIndicator,
  FormControl,
  createListResource,
  Dialog,
  ErrorMessage,
} from 'frappe-ui'
import { ref, onMounted, computed, reactive, watch, inject } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import Header from '@/components/Header.vue'
import { getFriendlyError } from '@/helpers/utils'

let session = inject('$session')

const route = useRoute()
const router = useRouter()

usePageMeta(() => {
  return {
    title: 'Register For Hackathon',
  }
})

const attend_option = [
  {
    title: 'Virtually',
    value: 0,
  },
  {
    title: 'In-Person',
    value: 1,
  },
]

let selected_attendance = ref(attend_option[0])

let participant = reactive({
  user_profile: '',
  full_name: '',
  email: '',
  user: '',
  git_profile: '',
  is_student: 0,
  organization: '',
  wants_to_attend_locally: '',
  localhost: '',
  subscribe_chapter_mailing: 1,
})

const hackathonId = ref(null)

const alreadyParticipant = createResource({
  url: 'frappe.client.get_count',
  onSuccess(data) {
    if (data > 0) {
      dialog_content.title = 'Already Registered'
      dialog_content.message = 'You have already registered for this hackathon. Redirecting...'
      show_dialog.value = true
      setTimeout(() => {
        router.push({
          name: 'InitialRegister',
          params: {
            permalink: hackathon.data.permalink,
          },
        })
      }, 3000)
    }
  },
})

const hackathon = createResource({
  url: 'fossunited.api.hackathon.get_hackathon',
  makeParams() {
    return {
      name: hackathonId.value,
    }
  },
  onSuccess(data) {
    alreadyParticipant.update({
      params: {
        doctype: 'FOSS Hackathon Participant',
        filters: {
          hackathon: data.name,
          user: session.user,
        },
      },
    })
    alreadyParticipant.fetch()
  },
})

const localhost = createListResource({
  doctype: 'FOSS Hackathon LocalHost',
  fields: ['*'],
  pageLength: 100,
})

watch(hackathon, () => {
  if (hackathon.data) {
    if (hackathon.data.has_localhosts) {
      localhost.update({
        filters: {
          parent_hackathon: hackathon.data.name,
          is_accepting_attendees: 1,
        },
      })
      localhost.fetch()
    }
  }
})

watch(selected_attendance, (value) => {
  participant.wants_to_attend_locally = value.value
  if (value.value == 0) {
    participant.localhost = ''
  }
})

let user_profile = createResource({
  url: 'fossunited.fossunited.utils.get_foss_profile',
  onSuccess(data) {
    participant.user_profile = data.name
    participant.full_name = data.full_name
    participant.email = data.user
    participant.git_profile = data.github
  },
})

onMounted(() => {
  const params = new URLSearchParams(window.location.search)
  if (params.has('id')) {
    hackathonId.value = params.get('id')
    hackathon.fetch()
  }
  if (session.user != 'Administrator' && session.user != 'Guest') {
    participant.user = session.user
    participant.email = session.user
    user_profile.update({
      params: {
        email: session.user,
      },
    })
    user_profile.fetch()
  }
})

const redirectToHackathon = computed(() => {
  if (hackathon.data) {
    return `${window.location.origin}/${hackathon.data.route}`
  }
  return window.location.origin
})

const show_dialog = ref(false)
const dialog_content = reactive({
  title: '',
  message: '',
})

const registrationErrors = computed(() => {
  const errors = []

  if (!participant.full_name) {
    errors.push('Name is required.')
  }
  if (!participant.organization) {
    errors.push('Organization / Institute is required.')
  }
  if (!participant.git_profile) {
    errors.push('Git Profile is required')
  }
  if (participant.git_profile && !participant.git_profile.startsWith('https://')) {
    errors.push('Enter a valid URL')
  }

  if (participant.wants_to_attend_locally && !participant.localhost) {
    errors.push('Please select an In-Person location.')
  }

  return errors
})

const registerForHackathon = createResource({
  url: 'fossunited.api.hackathon.create_participant',
  params: {
    hackathon: hackathon,
    participant: participant,
  },
  onSuccess(data) {
    router.push({
      name: 'InitialRegister',
      params: {
        permalink: hackathon.data.permalink,
      },
    })
  },
  onError(error) {
    dialog_content.title = 'Error'

    if (error?.response?.status === 429) {
      dialog_content.message = 'Too many attempts. Please wait a few minutes before trying again.'
    } else {
      dialog_content.message = getFriendlyError(error).message
    }

    show_dialog.value = true
  },
})

const errorsMessage = ref('')

const handleRegistration = () => {
  if (registerForHackathon.loading) return
  if (registrationErrors.value.length) {
    errorsMessage.value = registrationErrors.value.join(', ')
    return
  } else {
    errorsMessage.value = null
  }
  registerForHackathon.fetch()
}
</script>
