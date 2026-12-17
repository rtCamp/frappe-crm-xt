<template>
  <!-- Same card as CRM's NoteArea.vue -->
  <div
    v-for="meeting in meetings"
    :key="meeting.name"
    data-xt-meeting
    class="activity group flex h-48 cursor-pointer flex-col justify-between gap-2 rounded-5 bg-surface-gray-1 px-4 py-3 hover:bg-surface-gray-2"
    @click="openName = meeting.name"
  >
    <div class="flex items-center justify-between">
      <button
        type="button"
        class="min-w-0 truncate text-left text-lg-medium text-ink-gray-8"
      >
        {{ meeting.title }}
      </button>
      <Dropdown :options="actions(meeting)" class="h-6 w-6" @click.stop>
        <Button
          icon="lucide-more-horizontal"
          variant="ghost"
          class="!h-6 !w-6 hover:bg-surface-gray-2"
          :label="__('Meeting actions')"
          @click.stop.prevent
        />
      </Dropdown>
    </div>
    <!-- renderMarkdown() sanitizes, so v-html is safe here. A click anywhere opens the
      meeting, so its links only work there. -->
    <!-- eslint-disable vue/no-v-html -->
    <div
      style="pointer-events: none"
      class="prose-f prose-sm text-p-sm max-w-none text-ink-gray-5 flex-1 overflow-hidden prose-headings:my-1 prose-headings:text-p-sm prose-headings:font-medium prose-headings:text-ink-gray-7 [&>*:first-child]:mt-0"
      v-html="renderMarkdown(meeting.markdown.slice(0, PREVIEW_LENGTH))"
    />
    <!-- eslint-enable vue/no-v-html -->
    <div class="mt-1 flex items-center justify-between gap-2">
      <div class="flex items-center gap-2 truncate">
        <MeetingIcon />
        <div class="truncate text-sm text-ink-gray-8">{{ __('Meeting') }}</div>
      </div>
      <div class="truncate text-sm text-ink-gray-7">
        {{ formatDate(meeting.date) }}
      </div>
    </div>
  </div>

  <div v-if="failed" class="flex items-center gap-2 text-p-sm text-ink-gray-5">
    {{ __("Couldn't load the meetings") }}
    <Button :label="__('Retry')" @click="load" />
  </div>

  <!-- Same layout as CRM's NoteViewModal.vue -->
  <Dialog
    :open="Boolean(openMeeting)"
    size="2xl"
    @update:open="(open) => !open && (openName = '')"
  >
    <template #title>
      <div v-if="openMeeting" class="flex items-start justify-between gap-4">
        <h3 class="text-3xl-semibold leading-8 text-ink-gray-9">
          {{ openMeeting.title }}
        </h3>
        <div class="flex shrink-0 items-center gap-1">
          <Button
            :label="__('Edit')"
            iconLeft="lucide-edit-2"
            @click="edit(openMeeting)"
          />
          <Button
            variant="ghost"
            icon="lucide-link"
            :label="__('Copy link')"
            @click="copyLink(openMeeting)"
          />
        </div>
      </div>
    </template>
    <template v-if="openMeeting">
      <div class="mb-5 flex items-center gap-2 text-p-sm">
        <MeetingIcon />
        <span class="text-ink-gray-8">{{ __('Meeting') }}</span>
        <span class="text-ink-gray-5">·</span>
        <span class="text-ink-gray-5">{{ formatDate(openMeeting.date) }}</span>
      </div>
      <!-- renderMarkdown() sanitizes, so v-html is safe here -->
      <!-- eslint-disable vue/no-v-html -->
      <div
        class="prose-f max-h-[60vh] overflow-y-auto text-ink-gray-8 [&>*:first-child]:mt-0"
        v-html="renderMarkdown(openMeeting.markdown)"
      />
      <!-- eslint-enable vue/no-v-html -->
    </template>
  </Dialog>
</template>

<script setup>
import { computed, h, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { Button, dayjs, Dialog, Dropdown } from 'frappe-ui'
import { renderMarkdown } from '../utils/markdown'

const props = defineProps({
  doctype: { type: String, required: true },
  docname: { type: String, required: true },
})
/** Whether there is anything to show. */
const emit = defineEmits(['change'])

const __ = window.__ || ((s) => s)

// rtMinutes' endpoint for other apps; the only part of it this app uses.
const GET_MEETINGS = '/api/method/rtminutes.api.meetings.get_meetings'
// More than a card fits, without the whole transcript.
const PREVIEW_LENGTH = 1500

const meetings = ref([])
const failed = ref(false)
const openName = ref('')
const openMeeting = computed(() =>
  meetings.value.find((meeting) => meeting.name === openName.value),
)

const MeetingIcon = () =>
  h(
    'svg',
    {
      viewBox: '0 0 24 24',
      class: 'size-4 shrink-0 text-ink-gray-5',
      fill: 'none',
      stroke: 'currentColor',
      'stroke-width': 1.5,
      'stroke-linecap': 'round',
      'stroke-linejoin': 'round',
      'aria-hidden': 'true',
    },
    [
      h('path', {
        d: 'm16 13 5.223 3.482a.5.5 0 0 0 .777-.416V7.87a.5.5 0 0 0-.752-.432L16 10.5',
      }),
      h('rect', { x: 2, y: 6, width: 14, height: 12, rx: 2 }),
    ],
  )

let latest = 0
async function load() {
  const request = ++latest
  const query = new URLSearchParams({
    doctype: props.doctype,
    name: props.docname,
  })
  let rows = null
  try {
    const response = await fetch(`${GET_MEETINGS}?${query}`, {
      headers: { Accept: 'application/json' },
    })
    if (response.ok) rows = (await response.json()).message
  } catch (error) {
    console.warn('[crm-xt] meetings fetch error', error)
  }
  // Another lead or deal was opened meanwhile.
  if (request !== latest) return
  failed.value = !rows
  // A failed refresh keeps what is already shown.
  if (rows) meetings.value = rows
  emit('change', failed.value || meetings.value.length > 0)
}

watch(
  () => [props.doctype, props.docname],
  () => {
    meetings.value = []
    openName.value = ''
    load()
  },
  { immediate: true },
)

// CRM's socket, to read the list again when a meeting is linked or changes.
const socket =
  document.querySelector('#app')?.__vue_app__?.config.globalProperties.$socket
const onListUpdate = (data) => data?.doctype === 'Meeting' && load()
onMounted(() => {
  socket?.emit('doctype_subscribe', 'Meeting')
  socket?.on('list_update', onListUpdate)
})
onBeforeUnmount(() => {
  latest++
  socket?.off('list_update', onListUpdate)
  socket?.emit('doctype_unsubscribe', 'Meeting')
})

function actions(meeting) {
  return [
    {
      label: __('Edit'),
      icon: 'lucide-edit-2',
      onClick: () => edit(meeting),
    },
    {
      label: __('Copy link'),
      icon: 'lucide-link',
      onClick: () => copyLink(meeting),
    },
  ]
}

// Desk holds the only copy, so an edit there shows everywhere.
function edit(meeting) {
  window.open(meeting.url, '_blank', 'noopener')
}

async function copyLink(meeting) {
  try {
    await navigator.clipboard.writeText(window.location.origin + meeting.url)
    window.$toast.success(__('Copied to clipboard'))
  } catch {
    window.$toast.error(__("Couldn't copy the link"))
  }
}

function formatDate(date) {
  return dayjs(date).format('D MMM YYYY')
}
</script>
