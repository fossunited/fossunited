<template>
  <div v-if="chapter.doc" class="z-0 w-full px-4 py-8 md:p-8">
    <div class="my-4 flex flex-col gap-4 md:flex-row md:justify-between">
      <ChapterHeader :chapter="chapter" />
      <div class="flex items-start justify-between gap-5 md:flex-col md:items-end">
        <Button
          class="w-fit"
          size="md"
          label="Update Details"
          :icon-left="IconEdit"
          @click="updateDetails()"
        ></Button>
        <Button
          class="w-fit bg-green-600 text-ink-gray-9 hover:bg-green-700 disabled:cursor-not-allowed disabled:text-ink-base disabled:opacity-80"
          size="md"
          label="See on website"
          :icon-left="IconExternalLink"
          :disabled="!chapter.doc.is_published"
          @click="redirectRoute(`${chapter.doc.route}`)"
        ></Button>
      </div>
    </div>
    <div class="my-6 flex flex-col">
      <div class="border-b-2 pb-2 font-semibold text-ink-gray-8">Banner Image</div>
      <div class="my-1 p-2">
        <img
          :src="getBannerImage()"
          alt="Banner Image"
          class="aspect-[4.96/1] w-full rounded-6 object-cover"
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
                    : chapter.doc.banner_image
                      ? 'Change Image'
                      : 'Upload Image'
                "
                @click="openFileSelector"
              />
            </template>
          </FileUploader>
          <Button
            v-if="chapter.doc.banner_image"
            :variant="'subtle'"
            theme="red"
            :size="'md'"
            :label="'Remove Image'"
            @click="() => setBannerImage({ file_url: '' })"
          />
        </div>
        <div class="text-sm text-ink-gray-5">
          The ideal dimensions for a banner image are: 1240 x 300 (WxH)
        </div>
      </div>
      <div class="border-b-2 pb-2 font-semibold text-ink-gray-8">Chapter Logo</div>
      <div class="my-1 p-2">
        <img
          :src="getChapterLogo()"
          alt="Chapter Logo"
          class="aspect-[1/1] rounded-6 object-cover"
        />
        <div class="my-2 flex gap-2">
          <FileUploader
            :file-types="'image/*'"
            :private="false"
            :validate-file="validateFile"
            @success="(file) => setChapterLogo(file)"
          >
            <template #default="{ progress, uploading, openFileSelector }">
              <Button
                :variant="'subtle'"
                :size="'md'"
                :label="
                  uploading
                    ? `Uploading ${progress}`
                    : chapter.doc.chapter_logo
                      ? 'Change Image'
                      : 'Upload Image'
                "
                @click="openFileSelector"
              />
            </template>
          </FileUploader>
          <Button
            v-if="chapter.doc.chapter_logo"
            :variant="'subtle'"
            theme="red"
            :size="'md'"
            :label="'Remove Image'"
            @click="() => setChapterLogo({ file_url: '' })"
          />
        </div>
        <div class="text-sm text-ink-gray-5">
          The ideal dimensions for a chapter logo are: 120 x 120 (WxH)
        </div>
      </div>
    </div>
    <div class="my-6 flex flex-col">
      <div class="border-b-2 pb-2 font-semibold text-ink-gray-8">Edit Details</div>
      <div class="my-1 grid gap-4 p-2 sm:grid-cols-1 md:grid-cols-2">
        <FormControl
          v-model="chapter.doc.chapter_name"
          :type="'text'"
          size="md"
          :disabled="true"
          :label="chapter.doc.chapter_type == 'FOSS Club' ? 'Club Name' : 'Community Name'"
        />
        <FormControl
          v-model="chapter.doc.chapter_type"
          :type="'text'"
          size="md"
          :disabled="true"
          label="Chapter Type"
        />
        <div class="col-span-2">
          <TextEditor
            label="About Chapter"
            placeholder="Write a description about the chapter"
            :model-value="chapter.doc.about_chapter"
            @update:model-value="($event) => (chapter.doc.about_chapter = $event)"
          />
        </div>
      </div>
      <div v-if="['City Community', 'FOSS Club'].includes(chapter.doc.chapter_type)">
        <div class="border-b-2 pb-2 font-semibold text-ink-gray-8">Location</div>
        <div class="my-1 grid grid-cols-1 gap-4 p-2 md:grid-cols-2">
          <FormControl
            v-model="chapter.doc.city"
            :type="'text'"
            :disabled="true"
            size="md"
            label="City"
          />
          <FormControl
            v-model="chapter.doc.state"
            :type="'text'"
            size="md"
            :disabled="true"
            label="State"
          />
          <FormControl
            v-model="chapter.doc.country"
            :type="'text'"
            size="md"
            :disabled="true"
            label="Country"
          />
          <FormControl
            v-model="chapter.doc.google_map_link"
            :type="'url'"
            size="md"
            label="Map Link"
            description="Prefer OpenStreetMap (OSM) links, e.g., https://osmapp.org/"
          />
        </div>
      </div>
      <div class="border-b-2 pb-2 font-semibold text-ink-gray-8">Socials</div>
      <p class="mt-2 text-base leading-normal text-ink-gray-5">
        Add your social media links to help people connect with you.
        <br />Please enter the whole url of your social media profile.
        <i>Eg: https://twitter.com/fossunited</i>
      </p>
      <div class="my-1 grid grid-cols-1 gap-4 p-2 md:grid-cols-2">
        <FormControl v-model="chapter.doc.email" :type="'email'" size="md" label="Email">
          <template #prefix>
            <IconAt class="w-5 text-ink-gray-8" />
          </template>
        </FormControl>
        <FormControl
          v-model="chapter.doc.x"
          :type="'url'"
          size="md"
          label="Twitter"
          @blur="chapter.doc.x = ensureHttpsPrefix(chapter.doc.x)"
        >
          <template #prefix>
            <IconBrandX class="w-5 text-ink-gray-8" />
          </template>
        </FormControl>
        <FormControl
          v-model="chapter.doc.facebook"
          :type="'url'"
          size="md"
          label="Facebook"
          @blur="chapter.doc.facebook = ensureHttpsPrefix(chapter.doc.facebook)"
        >
          <template #prefix>
            <IconBrandFacebook class="w-5 text-ink-gray-8" />
          </template>
        </FormControl>
        <FormControl
          v-model="chapter.doc.linkedin"
          :type="'url'"
          size="md"
          label="LinkedIn"
          @blur="chapter.doc.linkedin = ensureHttpsPrefix(chapter.doc.linkedin)"
        >
          <template #prefix>
            <IconBrandLinkedin class="w-5 text-ink-gray-8" />
          </template>
        </FormControl>
        <FormControl
          v-model="chapter.doc.instagram"
          :type="'url'"
          size="md"
          label="Instagram"
          @blur="chapter.doc.instagram = ensureHttpsPrefix(chapter.doc.instagram)"
        >
          <template #prefix>
            <IconBrandInstagram class="w-5 text-ink-gray-8" />
          </template>
        </FormControl>
        <FormControl
          v-model="chapter.doc.mastodon"
          :type="'url'"
          size="md"
          label="Mastodon"
          @blur="chapter.doc.mastodon = ensureHttpsPrefix(chapter.doc.mastodon)"
        >
          <template #prefix>
            <IconBrandMastodon class="w-5 text-ink-gray-8" />
          </template>
        </FormControl>
        <FormControl
          v-model="chapter.doc.telegram"
          :type="'url'"
          size="md"
          label="Telegram"
          @blur="chapter.doc.telegram = ensureHttpsPrefix(chapter.doc.telegram)"
        >
          <template #prefix>
            <IconBrandTelegram class="w-5 text-ink-gray-8" />
          </template>
        </FormControl>
        <FormControl
          v-model="chapter.doc.zulip"
          :type="'url'"
          size="md"
          label="Zulip"
          @blur="chapter.doc.zulip = ensureHttpsPrefix(chapter.doc.zulip)"
        >
          <template #prefix>
            <IconBrandZulip class="w-5 text-ink-gray-8" />
          </template>
        </FormControl>
        <FormControl
          v-model="chapter.doc.bluesky"
          :type="'url'"
          size="md"
          label="Bluesky"
          @blur="chapter.doc.bluesky = ensureHttpsPrefix(chapter.doc.bluesky)"
        >
          <template #prefix>
            <IconBrandBluesky class="w-5 text-ink-gray-8" />
          </template>
        </FormControl>
        <FormControl
          v-model="chapter.doc.matrix"
          :type="'url'"
          size="md"
          label="Matrix"
          @blur="chapter.doc.matrix = ensureHttpsPrefix(chapter.doc.matrix)"
        >
          <template #prefix>
            <IconBrandMatrix class="w-5 text-ink-gray-8" />
          </template>
        </FormControl>
        <FormControl
          v-model="chapter.doc.whatsapp"
          :type="'url'"
          size="md"
          label="Whatsapp"
          @blur="chapter.doc.whatsapp = ensureHttpsPrefix(chapter.doc.whatsapp)"
        >
          <template #prefix>
            <IconBrandWhatsapp class="w-5 text-ink-gray-8" />
          </template>
        </FormControl>
        <FormControl
          v-model="chapter.doc.discord"
          :type="'url'"
          size="md"
          label="Discord"
          @blur="chapter.doc.discord = ensureHttpsPrefix(chapter.doc.discord)"
        >
          <template #prefix>
            <IconBrandDiscord class="w-5 text-ink-gray-8" />
          </template>
        </FormControl>
      </div>
    </div>

    <FormActionBar
      :document-resource="chapter"
      :is-saving="chapter.save.loading"
      @save="updateDetails"
    />
  </div>
</template>
<script setup>
import {
  IconAt,
  IconEdit,
  IconExternalLink,
  IconBrandFacebook,
  IconBrandInstagram,
  IconBrandLinkedin,
  IconBrandMastodon,
  IconBrandX,
  IconBrandTelegram,
  IconBrandZulip,
  IconBrandBluesky,
  IconBrandMatrix,
  IconBrandWhatsapp,
  IconBrandDiscord,
} from '@tabler/icons-vue'
import { createDocumentResource, FormControl, FileUploader } from 'frappe-ui'
import { useRoute } from 'vue-router'
import { toast } from 'vue-sonner'

import ChapterHeader from '@/components/ChapterHeader.vue'
import FormActionBar from '@/components/FormActionBar.vue'
import TextEditor from '@/components/ui/TextEditor.vue'
import { redirectRoute, ensureHttpsPrefix, showError } from '@/helpers/utils'

const route = useRoute()

const chapter = createDocumentResource({
  doctype: 'FOSS Chapter',
  name: route.params.id,
  fields: ['*'],
  auto: true,
})

const getBannerImage = () => {
  if (chapter.doc.banner_image) {
    return chapter.doc.banner_image
  } else if (chapter.doc.chapter_type == 'FOSS Club') {
    return '/assets/fossunited/images/chapter/foss_club_banner.png'
  } else {
    return '/assets/fossunited/images/chapter/city_community_banner.png'
  }
}

const validateFile = (file) => {
  let extn = file.name.split('.').pop().toLowerCase()
  if (!['png', 'jpg', 'jpeg', 'svg'].includes(extn)) {
    toast.error('Only PNG, SVG and JPG images are allowed')
    return 'Only PNG, SVG and JPG images are allowed'
  }
}
const setBannerImage = (file) => {
  chapter.setValue
    .submit({ banner_image: file.file_url })
    .then(() => {
      if (file.file_url) {
        toast.success('Banner Image updated successfully')
      } else {
        toast.info('Banner Image removed successfully')
      }
    })
    .catch((err) => showError(err, 'Failed to update banner image'))
}

const getChapterLogo = () => {
  if (chapter.doc.chapter_logo) {
    return chapter.doc.chapter_logo
  } else if (chapter.doc.chapter_type == 'FOSS Club') {
    return '/assets/fossunited/images/chapter/foss_club_profile.svg'
  } else {
    return '/assets/fossunited/images/chapter/city_community_profile.svg'
  }
}

const setChapterLogo = (file) => {
  chapter.setValue
    .submit({ chapter_logo: file.file_url })
    .then(() => {
      if (file.file_url) {
        toast.success('Chapter logo updated successfully')
      } else {
        toast.info('Chapter logo removed successfully')
      }
    })
    .catch((err) => showError(err, 'Failed to update chapter logo'))
}
const updateDetails = () => {
  chapter.save
    .submit()
    .then(() => {
      toast.success('Chapter details updated successfully')
    })
    .catch((error) => {
      showError(error, 'Failed to update chapter details')
    })
}
</script>
