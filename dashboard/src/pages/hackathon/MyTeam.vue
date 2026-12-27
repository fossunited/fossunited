<template>
  <Dialog v-model:open="inTeamManage" class="z-50">
    <template #title>
      <h3 class="text-lg-semibold">Manage Team</h3>
    </template>
    <HackathonTeamMember :team="team" :hackathon="hackathon.data" />
  </Dialog>
  <Header />
  <div v-if="hackathon.data" class="flex w-full items-center justify-center p-4">
    <div v-if="team.data" class="w-full max-w-screen-xl">
      <HackathonHeader :hackathon="hackathon" :show-banner="false" />
      <div
        v-if="inNameEdit"
        class="mb-4 flex w-full flex-col justify-between gap-4 md:flex-row md:items-center"
      >
        <input
          v-model="newTeamName"
          type="text"
          class="text-4xl-bold border-l-0 border-r-0 border-t-0 p-2 pt-4 text-ink-gray-9 focus:outline-none active:outline-none"
        />
        <div class="grid w-full grid-cols-2 gap-2 md:w-auto">
          <Button label="Discard" @click="inNameEdit = false" />
          <Button variant="solid" theme="green" label="Update" @click="updateTeamName" />
        </div>
      </div>
      <div v-else class="items-top prose mt-4 flex gap-4">
        <h2>{{ team.data.team_name }}</h2>
        <Button :icon="IconEdit" @click="inNameEdit = true" />
      </div>
      <div class="mb-4 grid w-full grid-cols-1 gap-6 md:grid-cols-2">
        <HackathonAttendanceMode :hackathon="hackathon" class="w-full" />
      </div>
      <hr />
      <div class="my-4 grid grid-cols-1 gap-6 py-4 md:grid-cols-2">
        <div
          v-if="hasProject.data == 0"
          class="flex flex-col justify-between gap-8 rounded-4 border-2 border-dashed border-gray-700 bg-surface-gray-1 p-5 text-ink-gray-6"
        >
          <div class="text-base-semibold uppercase">Project</div>
          <div class="flex items-end justify-between">
            <div class="flex flex-col gap-2">
              <div class="text-md-medium uppercase">No Project Found</div>
              <div class="text-sm">Set up your project for the hackathon</div>
            </div>
            <Button
              variant="solid"
              class="w-fit"
              size="sm"
              label="Create"
              @click="
                $router.push(
                  `/hack/${hackathon.data.permalink}/create-project?team=${team.data.name}`,
                )
              "
            />
          </div>
        </div>
        <div
          v-else
          class="flex flex-col justify-between gap-8 rounded-4 border border-outline-gray-3 bg-surface-gray-1 p-5"
        >
          <div class="text-base-semibold uppercase">Project</div>
          <div class="flex items-end justify-between">
            <div class="flex flex-col gap-2">
              <div class="text-md-medium break-all uppercase">
                {{ project.data?.title }}
              </div>
              <div class="text-sm">{{ project.data?.short_description }}</div>
            </div>
            <Button
              variant="solid"
              class="w-fit"
              size="sm"
              label="Manage"
              @click="
                $router.push({
                  name: 'MyHackathonProject',
                })
              "
            />
          </div>
        </div>
        <div class="flex flex-col justify-between gap-8 rounded-4 border p-5">
          <div class="text-base-semibold uppercase">Team</div>
          <div class="flex items-end justify-between">
            <div class="text-md-medium uppercase">{{ team.data.members.length }} Members</div>
            <Button class="w-fit" size="sm" label="Manage" @click="inTeamManage = true" />
          </div>
        </div>
      </div>
      <div class="my-2 grid grid-cols-1 gap-4 md:grid-cols-2">
        <div
          v-if="hackathon.data.hackathon_rules"
          class="w-full rounded-4 bg-surface-gray-1 p-4 text-ink-gray-8"
        >
          <h3 class="text-md-semibold">Hackathon Rules</h3>
          <div class="prose leading-normal" v-html="hackathon.data.hackathon_rules"></div>
        </div>
      </div>
    </div>
  </div>
</template>
<script setup>
import { IconEdit } from '@tabler/icons-vue'
import { createResource, usePageMeta, Dialog } from 'frappe-ui'
import { inject, ref } from 'vue'
import { useRoute } from 'vue-router'
import { toast } from 'vue-sonner'

import HackathonAttendanceMode from '@/components/hackathon/HackathonAttendanceMode.vue'
import HackathonHeader from '@/components/hackathon/HackathonParticipantHeader.vue'
import HackathonTeamMember from '@/components/hackathon/HackathonTeamMember.vue'
import Header from '@/components/Header.vue'

const session = inject('$session')
const route = useRoute()
const newTeamName = ref('')
const inNameEdit = ref(false)
const inTeamManage = ref(false)
const inAddMember = ref(false)

usePageMeta(() => ({
  title: 'My Team',
}))

const project = createResource({
  url: 'fossunited.api.hackathon.get_project_by_team',
})

const hasProject = createResource({
  url: 'frappe.client.get_count',
  onSuccess(data) {
    if (data > 0) {
      project.update({
        params: {
          hackathon: hackathon.data.name,
          team: team.data.name,
        },
      })
      project.fetch()
    }
  },
})

const team = createResource({
  url: 'fossunited.api.hackathon.get_team_by_member_email',
  onSuccess(data) {
    newTeamName.value = data.team_name
    hasProject.update({
      params: {
        doctype: 'FOSS Hackathon Project',
        filters: {
          team: data.name,
          hackathon: hackathon.data.name,
        },
      },
    })
    hasProject.fetch()
  },
  transform(data) {
    data.members.forEach((member) => {
      let profile = createResource({
        url: 'fossunited.fossunited.utils.get_foss_profile',
        params: {
          email: member.email,
        },
        auto: true,
        onSuccess(data) {
          member.profile_photo = data.profile_photo
            ? data.profile_photo
            : '/assets/fossunited/images/defaults/user_profile_image.png'
        },
      })
    })
    return data
  },
})

const hackathon = createResource({
  url: 'fossunited.api.hackathon.get_hackathon_from_permalink',
  params: {
    permalink: route.params.permalink,
  },
  auto: true,
  onSuccess: (data) => {
    team.update({
      params: {
        hackathon: data.name,
        email: session.user,
      },
    })
    team.fetch()
  },
})

const updateTeamName = () => {
  createResource({
    url: 'frappe.client.set_value',
    params: {
      doctype: 'FOSS Hackathon Team',
      name: team.data.name,
      fieldname: 'team_name',
      value: newTeamName.value,
    },
    auto: true,
    onSuccess: () => {
      inNameEdit.value = false
      team.fetch()
    },
    onError: (error) => {
      toast.error('Error updating team name' + error.message)
    },
  })
}

const removeMember = (member) => {
  createResource({
    url: 'frappe.client.set_value',
    params: {
      doctype: 'FOSS Hackathon Team',
      name: team.data.name,
      fieldname: 'members',
      value: team.data.members.filter((m) => m.email != member.email),
    },
    auto: true,
    onSuccess: () => {
      team.fetch()
    },
    onError: (error) => {
      toast.error('Error removing member' + error.message)
    },
  })
}
</script>
