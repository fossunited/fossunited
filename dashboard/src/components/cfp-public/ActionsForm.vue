<template>
  <Dialog
    v-model:open="showConfirmDialog"
    class="z-50"
    title="Confirm Action"
    :message="`Are you sure you want to ${submission.doc.is_withdrawn ? 'un-withdraw' : 'withdraw'} the CFP?`"
    :icon="IconAlertTriangle"
    theme="amber"
    :actions="[
      {
        label: 'Confirm',
        variant: 'solid',
        onClick: () => toggleWithdrawCFP(),
      },
      {
        label: 'Cancel',
        onClick: ({ close }) => close(),
      },
    ]"
  />
  <div class="flex w-full flex-col gap-8 rounded-4 border bg-surface-base p-4 md:p-8">
    <h4 class="flex items-center gap-2 font-semibold">
      <span>Actions</span>
    </h4>
    <div class="grid grid-cols-1 gap-4 md:grid-cols-2">
      <div
        v-if="!submission.doc.is_withdrawn"
        class="flex justify-between gap-4 rounded-4 border border-red-400 p-4"
      >
        <div class="flex flex-col gap-2">
          <h5 class="font-semibold">Withdraw Proposal</h5>
          <p>
            The proposal will be removed from the list of CFP submissions and will not be
            considered for the event.
          </p>
        </div>
        <Button label="Withdraw" size="md" theme="red" @click="showConfirmDialog = true" />
      </div>
      <div v-else>
        <div class="flex justify-between gap-4 rounded-4 border p-4">
          <div class="flex flex-col gap-2">
            <h5 class="font-semibold">
              The proposal is currently <span class="text-red-500">withdrawn</span>
            </h5>
            <p class="text-base text-ink-gray-5">
              You can un-withdraw the proposal to make it visible to the reviewers.
            </p>
          </div>
          <Button label="Un-Withdraw" size="md" theme="green" @click="showConfirmDialog = true" />
        </div>
      </div>
    </div>
  </div>
</template>
<script setup>
import { IconAlertTriangle } from '@tabler/icons-vue'
import { Button, Dialog, createDocumentResource } from 'frappe-ui'
import { ref, inject } from 'vue'
import { toast } from 'vue-sonner'

import { showError } from '@/helpers/utils'

const cfpid = defineModel('cfpid', {
  type: String,
  required: true,
})

const showConfirmDialog = ref(false)

const submission = inject('submission')

const toggleWithdrawCFP = () => {
  submission.setValue
    .submit({
      is_withdrawn: !submission.doc.is_withdrawn,
    })
    .then(() => {
      toast.success('Proposal Withdrawal Status Changed!')
    })
    .catch((err) => {
      showError(err, 'Failed to change the withdrawal status')
    })
  showConfirmDialog.value = false
}
</script>
