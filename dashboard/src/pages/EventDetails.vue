<template>
  <div v-if="event.doc" class="z-0 min-h-screen w-full px-4 py-8 pb-24 md:p-8">
    <div class="flex flex-col justify-between gap-2 md:flex-row">
      <EventHeader
        :event="event.doc"
        :form-exists="true"
        :form="{
          data: {
            is_published: event.doc.is_published,
            doctype: 'Event',
          },
        }"
      />
      <div class="flex items-center gap-2">
        <Button
          class="w-fit"
          size="md"
          :theme="event.doc.is_published ? 'red' : 'green'"
          :icon-left="event.doc.is_published ? IconCancel : IconEye"
          :label="event.doc.is_published ? 'Unpublish Event' : 'Publish Event'"
          @click="togglePublishEvent"
        />
        <Button
          class="w-fit"
          size="md"
          label="Update Details"
          :icon-left="IconEdit"
          @click="updateDetails()"
        ></Button>
      </div>
    </div>
    <div class="my-6 flex flex-col gap-3">
      <div class="border-b-2 pb-2 font-semibold text-ink-gray-8">Banner Image</div>
      <div>
        <img
          :src="getBannerImage()"
          alt="Banner Image"
          class="aspect-[1/1] w-[280px] rounded-6 border object-cover"
        />
        <div class="my-2 flex gap-2">
          <FileUploader
            :file-types="'image/*'"
            :private="false"
            :validate-file="validateFile"
            @success="(file) => setBannerImage(file)"
          >
            <template #default="{ progress, uploading, openFileSelector }">
              <Button
                :variant="'subtle'"
                :size="'md'"
                :label="
                  uploading
                    ? `Uploading ${progress}`
                    : event.doc.banner_image
                      ? 'Change Image'
                      : 'Upload Image'
                "
                @click="openFileSelector"
              />
            </template>
          </FileUploader>
          <Button
            v-if="event.doc.banner_image"
            :variant="'subtle'"
            theme="red"
            :size="'md'"
            :label="'Remove Image'"
            @click="() => setBannerImage({ file_url: '' })"
          />
        </div>
        <div class="text-sm text-ink-gray-5">
          The ideal dimensions for a banner image are: 280px x 280px (WxH) (1:1)
        </div>
      </div>
    </div>
    <div class="my-6 flex flex-col">
      <div class="border-b-2 pb-2 font-semibold text-ink-gray-8">Event Details</div>
      <div class="my-1 grid gap-x-4 gap-y-6 p-2 sm:grid-cols-1 md:grid-cols-2">
        <FormControl
          v-model="event.doc.event_permalink"
          :type="'text'"
          size="md"
          label="Event Permalink"
          description="This text will be added to the event URL, creating a link in the format: <event-page>/<event-permalink>. Use '-' instead of spaces."
          @input="onPermalinkInput"
        />
        <div class="flex flex-col gap-2">
          <FormControl
            :disabled="true"
            :value="getEventLink()"
            type="url"
            size="md"
            label="Event Link"
            description="The event URL will appear as shown above, using the structure: <event-page>/<event-permalink>."
          >
            <template #suffix>
              <CopyToClipboardButton :value="getEventLink()" />
            </template>
          </FormControl>
          <Button
            label="See on Website"
            class="w-fit"
            :icon-right="IconExternalLink"
            :href="createAbsoluteUrlFromRoute(event.doc.route)"
            :disabled="['Draft', 'Cancelled'].includes(event.doc.status)"
          />
        </div>
        <FormControl v-model="event.doc.event_name" :type="'text'" size="md" label="Event Name" />
        <FormControl
          v-model="event.doc.status"
          :type="'select'"
          :options="[
            {
              label: 'Draft',
              value: 'Draft',
            },
            {
              label: 'Live',
              value: 'Live',
            },
            {
              label: 'Concluded',
              value: 'Concluded',
            },
            {
              label: 'Cancelled',
              value: 'Cancelled',
            },
          ]"
          size="md"
          label="Event Status"
          description="Current status of the event."
        />
        <FormControl
          v-model="event.doc.event_type"
          :type="'select'"
          :options="eventTypeOptions.data"
          size="md"
          label="Event Type"
        />
        <FormControl
          v-model="event.doc.event_bio"
          :type="'text'"
          size="md"
          label="Short Event Bio"
          description="This bio may be used in OG images and in event cards. Typically it is a one-liner."
        />
        <FormControl
          v-model="event.doc.show_speakers"
          :type="'checkbox'"
          size="md"
          label="Show Speakers Tab"
          description="Show speakers (added in event schedule) profile linked to their proposals."
        />
        <div class="flex flex-col gap-2">
          <FormControl
            v-model="event.doc.deck_link"
            type="url"
            size="md"
            label="Deck Link"
            description="Link to the event's slide/sponsorship deck. Shared with partners and sponsors."
          />
          <FileUploader
            :file-types="'application/pdf'"
            :private="false"
            :validate-file="validateDeckFile"
            @success="(file) => setDeckLink(file.file_url)"
            @failure="
              (error) => toast.error('Failed to upload deck', { description: error?.message })
            "
          >
            <template #default="{ progress, uploading, error, openFileSelector }">
              <div class="flex flex-col gap-1">
                <Button
                  :variant="'subtle'"
                  :size="'sm'"
                  class="w-fit"
                  :label="uploading ? `Uploading ${progress}` : 'Or upload a PDF'"
                  @click="openFileSelector"
                />
                <div v-if="error" class="text-sm text-ink-red-8">{{ error }}</div>
              </div>
            </template>
          </FileUploader>
        </div>
        <TextEditor
          label="Event Description"
          class="col-span-2"
          :model-value="event.doc.event_description"
          @update:model-value="($event) => (event.doc.event_description = $event)"
        />
      </div>
    </div>
    <div class="my-6 flex flex-col">
      <div class="border-b-2 pb-2 font-semibold text-ink-gray-8">Event Timeline</div>
      <div class="my-1 grid gap-x-4 gap-y-6 p-2 sm:grid-cols-1 md:grid-cols-2">
        <FormControl
          v-model="event.doc.event_start_date"
          :type="'datetime-local'"
          label="Event Start Date & Time"
          size="md"
        />
        <FormControl
          v-model="event.doc.event_end_date"
          :type="'datetime-local'"
          label="Event End Date & Time"
          size="md"
        />
      </div>
    </div>
    <div class="my-6 flex flex-col">
      <div class="border-b-2 pb-2 font-semibold text-ink-gray-8">Livestreaming</div>
      <div class="my-1 grid gap-x-4 gap-y-6 p-2 sm:grid-cols-1 md:grid-cols-2">
        <FormControl
          v-model="event.doc.livestream_link"
          type="url"
          label="Livestream Link"
          size="md"
        />
        <FormControl
          v-model="event.doc.livestream_embed_link"
          type="url"
          label="Recorded Video Link"
          description="Provide a link to the event recording."
          size="md"
        />
      </div>
    </div>
    <div class="my-6 flex flex-col">
      <div class="border-b-2 pb-2 font-semibold text-ink-gray-8">Location Details</div>
      <div class="my-1 grid gap-x-4 gap-y-6 p-2 sm:grid-cols-1 md:grid-cols-2">
        <FormControl
          v-model="event.doc.event_location"
          :type="'text'"
          label="Location"
          size="md"
          description="Event Venue if offline else Jitsi meet or Online"
        />
        <FormControl
          v-model="event.doc.map_link"
          :type="'url'"
          label="Map Link"
          side="md"
          description="Prefer OpenStreetMap (OSM) links, e.g., https://osmapp.org/"
        />
        <FormControl
          v-model="event.doc.catering"
          :type="'select'"
          :options="[
            { label: 'None', value: 'None' },
            { label: 'Lunch only', value: 'Lunch only' },
            { label: 'Breakfast + Lunch', value: 'Breakfast + Lunch' },
            { label: 'Coffee/Tea only', value: 'Coffee/Tea only' },
          ]"
          size="md"
          label="Lunch & Food"
          description="If event provides any catering for attendees. Shown on the ticket page."
        />
      </div>
    </div>

    <div class="my-6 flex flex-col">
      <div class="border-b-2 pb-2 font-semibold text-ink-gray-8">Ticket Settings</div>
      <div class="my-1 grid gap-x-4 gap-y-6 p-2 sm:grid-cols-1 md:grid-cols-2">
        <FormControl
          v-model="event.doc.is_paid_event"
          type="checkbox"
          size="md"
          label="Paid Event"
          description="Enable ticket purchases for this event."
        />
        <FormControl
          v-if="event.doc.is_paid_event"
          v-model="event.doc.ticket_form_description"
          type="textarea"
          size="md"
          label="Ticket Form Description"
          description="Input markdown (bold, italic, bullet points, headings). Shown at the top of the ticket purchase page."
          class="col-span-2 [&_textarea]:min-h-[200px]"
        />
      </div>
    </div>

    <FormActionBar
      :document-resource="event"
      :is-saving="event.save.loading"
      @save="updateDetails"
    />
  </div>
</template>

<script setup>
import { IconEdit, IconExternalLink, IconCancel, IconEye } from '@tabler/icons-vue'
import { createDocumentResource, createResource, FileUploader, FormControl } from 'frappe-ui'
import { inject } from 'vue'
import { useRoute } from 'vue-router'
import { toast } from 'vue-sonner'

import CopyToClipboardButton from '@/components/CopyToClipboardButton.vue'
import EventHeader from '@/components/EventHeader.vue'
import FormActionBar from '@/components/FormActionBar.vue'
import TextEditor from '@/components/ui/TextEditor.vue'
import { createAbsoluteUrlFromRoute, showError } from '@/helpers/utils'

const route = useRoute()
const event = createDocumentResource({
  doctype: 'FOSS Chapter Event',
  name: route.params.id,
  fields: ['*'],
  auto: true,
})
const chapter = inject('chapter')

const validateFile = (file) => {
  let extn = file.name.split('.').pop().toLowerCase()
  if (!['png', 'jpg', 'jpeg'].includes(extn)) {
    toast.error('Only PNG and JPG images are allowed')
    return 'Only PNG and JPG images are allowed'
  }
}

const validateDeckFile = (file) => {
  let extn = file.name.split('.').pop().toLowerCase()
  if (extn !== 'pdf') {
    toast.error('Only PDF files are allowed')
    return 'Only PDF files are allowed'
  }
}

const setDeckLink = (fileUrl) => {
  const absoluteUrl = fileUrl.startsWith('http') ? fileUrl : window.location.origin + fileUrl
  event.doc.deck_link = absoluteUrl
  event.save
    .submit()
    .then(() => toast.success('Deck uploaded successfully'))
    .catch((error) => showError(error, 'Failed to save deck link'))
}

const getBannerImage = () => {
  if (event.doc.banner_image) {
    return event.doc.banner_image
  }
  return '/assets/fossunited/images/defaults/event_banner.png'
}

const setBannerImage = (file) => {
  event.setValue
    .submit({ banner_image: file.file_url })
    .then(() => {
      if (file.file_url) {
        toast.success('Banner image uploaded successfully')
      } else {
        toast.info('Banner image removed successfully, will default to chapter banner if set.')
      }
    })
    .catch((err) => showError(err, 'Failed to update banner image'))
}

const eventTypeOptions = createResource({
  url: 'fossunited.fossunited.utils.get_select_field_options',
  makeParams() {
    return {
      doctype_name: 'FOSS Chapter Event',
      fieldname: 'event_type',
    }
  },
  auto: true,
  transform(data) {
    return data.map((opt) => ({ label: opt, value: opt }))
  },
})

const updateDetails = () => {
  event.save
    .submit()
    .then(() => {
      toast.success('Event details updated successfully')
    })
    .catch((error) => {
      showError(error, 'Failed to update event details')
    })
}

const sluggify = (text) => {
  return text
    .toLowerCase()
    .replace(/[^a-z0-9\s-]/g, '')
    .trim()
    .replace(/[\s_-]+/g, '-')
    .replace(/^-+|-+$/g, '')
}

const onPermalinkInput = (eventInput) => {
  const input = eventInput.target?.value ?? ''
  event.doc.event_permalink = sluggify(input)
}

const togglePublishEvent = async () => {
  try {
    if (event.doc.is_published) {
      if (!confirm('Are you sure you want to unpublish this event?')) return
    }
    await event.setValue.submit({
      is_published: !event.doc.is_published,
    })

    toast.success(event.doc.is_published ? 'Event published successfully' : 'Event unpublished')
  } catch (err) {
    showError(err, 'Failed to update publish status')
  }
}

const getEventLink = () => {
  const slug = sluggify(event.doc.event_permalink || '')
  const event_route = createAbsoluteUrlFromRoute(chapter.data?.route + '/' + slug)
  return event_route.replace(/(^\w+:|^)\/\//, '')
}
</script>
