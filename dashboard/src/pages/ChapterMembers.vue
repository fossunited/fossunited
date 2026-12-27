<template>
  <div
    v-if="chapter.doc"
    class="z-0 min-h-screen w-full px-4 py-8 md:p-8"
    :class="chapter.get.loading ? 'animate-pulse' : ''"
  >
    <div class="mt-4 flex justify-between">
      <ChapterHeader :chapter="chapter" />
    </div>
    <div class="mt-4 flex w-fit flex-col gap-3">
      <div class="text-base text-ink-gray-5">Manage team members of your chapter.</div>
      <Button
        class="w-fit"
        label="Add New Member"
        v-if="isCoreTeam()"
        :icon-left="IconPlus"
        size="md"
        @click="showAddmodal = true"
      />
    </div>
    <div class="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
      <Card
        v-for="member in chapter.doc.chapter_members"
        :key="member.name"
        :title="member.full_name"
      >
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

    <!-- REMOVE A MEMBER -->
    <div v-if="selectedMember">
      <Dialog
        v-model:open="showRemoveModal"
        class="z-50"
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
      >
      </Dialog>
    </div>

    <!-- EDIT MEMBER ROLE -->
    <div v-if="selectedMember && showEditmodal">
      <EditMemberDialog
        v-model:open="showEditmodal"
        class="z-50"
        :chapter="chapter"
        :member="selectedMember"
        :isCoreTeam="isCoreTeam()"
        @update:edit-member="editNewMember"
        @close-dialog="showEditmodal = false"
      />
    </div>

    <!-- ADD NEW MEMBER -->
    <div v-if="showAddmodal">
      <AddMemberDialog
        v-model:open="showAddmodal"
        class="z-50"
        :chapter="chapter"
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
import ChapterHeader from '@/components/ChapterHeader.vue'
import Card from '@/components/ui/Card.vue'
import { showError } from '@/helpers/utils'

const session = inject('$session')
const route = useRoute()

const isCoreTeam = () => {
  const me = chapter.doc?.chapter_members?.find((m) => m.email === session.user)
  return me ? me.role === 'Core Team Member' : false
}

const chapter = createDocumentResource({
  doctype: 'FOSS Chapter',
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
  chapter.setValue
    .submit({ chapter_members: members })
    .catch((err) => showError(err, 'Failed to update chapter members'))
}

const editNewMember = (member, role) => {
  showEditmodal.value = false
  let updatedMembers = chapter.doc.chapter_members
  updatedMembers.forEach((m, idx) => {
    if (m.idx === member.idx) {
      m.role = role
    }
    m.idx = idx + 1
  })
  saveMembers(updatedMembers)
}

const addNewMember = (newMembers, role) => {
  showAddmodal.value = false
  const updatedMembers = chapter.doc.chapter_members.concat(
    newMembers.map((value, idx) => {
      return {
        idx: chapter.doc.chapter_members.length + idx + 1,
        chapter_member: value.value,
        role: role,
      }
    }),
  )
  saveMembers(updatedMembers)
}

const showRemoveModal = ref(false)
const selectedMember = ref(null)

const handleRemoveModal = (member) => {
  showRemoveModal.value = true
  selectedMember.value = member
}

const removeMember = (member) => {
  let updatedMembers = chapter.doc.chapter_members.filter((m) => m.idx !== member.idx)
  updatedMembers.forEach((m, idx) => {
    m.idx = idx + 1
  })
  saveMembers(updatedMembers)
}
</script>
