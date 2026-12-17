/**
 * Lists the rtMinutes meetings linked to a lead or deal after the notes in CRM's Notes tab.
 *
 * CRM owns the tab's DOM, so the cards live in one host element that is moved to wherever the
 * notes are: inside CRM's grid when there are notes, or in place of "No Notes Found".
 */
import { createApp, h, reactive } from 'vue'
import MeetingCards from '../components/MeetingCards.vue'

// CRM's own classes for the notes grid, for when it isn't there to join.
const GRID =
  'grid grid-cols-1 gap-4 px-3 pb-3 sm:px-10 sm:pb-5 lg:grid-cols-2 xl:grid-cols-3'

const doc = reactive({ doctype: '', docname: '' })
let app = null
let host = null
let hasCards = false
let hiddenEmptyState = null

/** Where the notes are shown, or null when the Notes tab isn't open or is still loading. */
function findNotes() {
  // The tab's value ends the panel's id, and isn't translated like its label.
  const panel = document.querySelector(
    '[role="tabpanel"][id$="-content-notes"]:not([hidden])',
  )
  const scroller = panel?.querySelector('.overflow-y-auto')
  if (!scroller || scroller.querySelector(':scope > * > .animate-spin')) {
    return null
  }
  const grid = scroller.querySelector(':scope > .activities > .grid')
  return { scroller, grid }
}

function mount() {
  host = document.createElement('div')
  host.setAttribute('data-xt-meetings', '')
  app = createApp({
    render: () =>
      h(MeetingCards, {
        ...doc,
        onChange: (shown) => {
          hasCards = shown
          syncMeetings(doc)
        },
      }),
  })
  app.config.globalProperties.__ = window.__ || ((s) => s)
  app.mount(host)
}

function unmount() {
  showEmptyState()
  app?.unmount()
  host?.remove()
  app = host = null
  hasCards = false
}

function showEmptyState() {
  if (hiddenEmptyState) hiddenEmptyState.style.display = ''
  hiddenEmptyState = null
}

/** Puts the cards in place. Safe to call on every DOM change: it only changes what's wrong. */
export function syncMeetings(current) {
  // Set by www/crm.py when rtMinutes is installed.
  if (!window.has_meetings) return

  const notes = current && findNotes()
  if (!notes) {
    if (app) unmount()
    return
  }

  doc.doctype = current.doctype
  doc.docname = current.docname
  if (!app) mount()

  const { scroller, grid } = notes
  const parent = grid || scroller
  if (host.parentNode !== parent) parent.appendChild(host)
  // In CRM's grid the host steps aside, so each card is a grid item like the notes.
  const display = grid ? 'contents' : ''
  if (host.style.display !== display) host.style.display = display
  const className = grid ? '' : GRID
  if (host.className !== className) host.className = className

  const emptyState =
    !grid && hasCards
      ? [...scroller.children].find((child) => child !== host)
      : null
  if (hiddenEmptyState !== emptyState) {
    showEmptyState()
    if (emptyState) emptyState.style.display = 'none'
    hiddenEmptyState = emptyState
  }
}
