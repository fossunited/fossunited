<template>
  <div v-if="event.doc" class="z-0 min-h-screen w-full px-4 py-8 md:p-8">
    <EventHeader :event="event.doc" />

    <div class="mt-4 flex w-fit flex-col gap-3">
      <div class="text-base text-ink-gray-5">Manage volunteers of the event.</div>
      <Button
        class="w-fit"
        label="Add Volunteer"
        v-if="isCoreTeam()"
        :icon-left="IconPlus"
        size="md"
        @click="showAddmodal = true"
      />
    </div>

    <!-- VOLUNTEERS GRID -->
    <div class="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
      <Card v-for="member in event.doc.event_members" :key="member.name" :title="member.full_name">
        <template v-if="member.email != session.user && isCoreTeam()" #actions>
          <Button label="Edit" @click="handleEditmodal(member)" />
          <Button theme="red" label="Remove" @click="handleRemoveModal(member)" />
        </template>
        <template v-if="member.email === session.user" #actions>
          <Button label="Edit" @click="handleEditmodal(member)" />
          <Button theme="red" label="Remove" @click="handleRemoveModal(member)" />
        </template>
        <div class="flex justify-between">
          <div class="flex flex-col gap-2">
            <div class="text-base text-ink-gray-5">{{ member.email }}</div>
            <Badge
              class="w-fit"
              :label="member.role"
              :theme="member.role === 'Core Team Member' ? 'blue' : 'gray'"
              size="md"
            />
          </div>
        </div>
      </Card>
    </div>

    <div v-if="selectedMember">
      <Dialog
        v-model:open="showRemoveModal"
        title="Remove Team Member?"
        :message="`Are you sure you want to remove ${selectedMember.full_name} from the team?`"
        :actions="[
          {
            label: 'Cancel',
            theme: 'gray',
            onClick: () => {
              showRemoveModal = false
            },
          },
          {
            label: 'Remove',
            theme: 'red',
            onClick: () => {
              removeMember(selectedMember)
              showRemoveModal = false
            },
          },
        ]"
        class="z-50"
      >
      </Dialog>
    </div>

    <!-- EDIT MEMBER ROLE -->
    <div v-if="selectedMember && showEditmodal">
      <EditMemberDialog
        v-model:open="showEditmodal"
        class="z-50"
        :event="event"
        :member="selectedMember"
        :isCoreTeam="isCoreTeam()"
        @update:edit-member="editNewMember"
        @close-dialog="showEditmodal = false"
      />
    </div>

    <div v-if="showAddmodal">
      <AddMemberDialog
        v-model:open="showAddmodal"
        class="z-50"
        :event="event"
        @update:add-member="addNewMember"
        @close-dialog="showAddmodal = false"
      />
    </div>
  </div>
</template>
<script setup>
import { IconPlus } from '@tabler/icons-vue'
import { createDocumentResource, Badge, Dialog } from 'frappe-ui'
import { ref, inject } from 'vue'
import { useRoute } from 'vue-router'

import AddMemberDialog from '@/components/chapter/AddMember.vue'
import EditMemberDialog from '@/components/chapter/EditMember.vue'
import EventHeader from '@/components/EventHeader.vue'
import Card from '@/components/ui/Card.vue'
import { showError } from '@/helpers/utils'
const session = inject('$session')

const route = useRoute()

const isCoreTeam = () => {
  const me = event.doc?.event_members?.find((m) => m.email === session.user)
  return me ? me.role === 'Core Team Member' : false
}

const event = createDocumentResource({
  doctype: 'FOSS Chapter Event',
  name: route.params.id,
  fields: ['*'],
  auto: true,
})

const showAddmodal = ref(false)
const showEditmodal = ref(false)

const handleEditmodal = (member) => {
  showEditmodal.value = true
  selectedMember.value = member
}

const saveMembers = (members) => {
  event.setValue
    .submit({ event_members: members })
    .catch((err) => showError(err, 'Failed to update volunteers'))
}

const editNewMember = (member, role) => {
  showEditmodal.value = false
  let updatedMembers = event.doc.event_members
  updatedMembers.forEach((m, idx) => {
    if (m.idx === member.idx) {
      m.role = role
    }
    m.idx = idx + 1
  })
  saveMembers(updatedMembers)
}

const addNewMember = (newMembers, role) => {
  const updatedMembers = event.doc.event_members.concat(
    newMembers.map((value, idx) => {
      return {
        idx: event.doc.event_members.length + idx + 1,
        member: value.value,
        role: role,
      }
    }),
  )
  saveMembers(updatedMembers)
  showAddmodal.value = false
}

const showRemoveModal = ref(false)
const selectedMember = ref(null)

const handleRemoveModal = (member) => {
  showRemoveModal.value = true
  selectedMember.value = member
}
const removeMember = (member) => {
  const updatedMembers = event.doc.event_members.filter((m) => m.idx !== member.idx)
  updatedMembers.forEach((m, idx) => {
    m.idx = idx + 1
  })
  saveMembers(updatedMembers)
}
</script>
