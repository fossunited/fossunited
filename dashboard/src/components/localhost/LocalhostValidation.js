import { createResource } from 'frappe-ui'
import { ref } from 'vue'
import { useRouter } from 'vue-router'

import { getFriendlyError } from '@/helpers/utils'

export function LocalhostValidation(localhostId, redirectRoute = 'MyLocalhosts') {
  const router = useRouter()
  const isValidated = ref(false)
  const dialogMessage = ref('')
  const showDialog = ref(false)

  const validateSessionUser = (onSuccessCallback) => {
    createResource({
      url: 'fossunited.utils.decorators.is_localhost_organizer',
      params: {
        localhost_id: localhostId,
      },
      auto: true,
      onSuccess(data) {
        isValidated.value = true
        if (onSuccessCallback) {
          onSuccessCallback(data)
        }
      },
      onError(error) {
        isValidated.value = false
        dialogMessage.value = getFriendlyError(error).message
        showDialog.value = true
        setTimeout(() => {
          router.push({ name: redirectRoute })
        }, 2000)
      },
    })
  }

  return {
    isValidated,
    dialogMessage,
    showDialog,
    validateSessionUser,
  }
}
