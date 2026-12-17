import DOMPurify from 'dompurify'
import { Marked } from 'marked'

// Links leave CRM, so they open in a new tab.
const marked = new Marked({
  renderer: {
    link({ href, tokens }) {
      const text = this.parser.parseInline(tokens)
      const url = href.replace(/"/g, '&quot;')
      return `<a href="${url}" target="_blank" rel="noopener">${text}</a>`
    },
  },
})

/** Markdown as HTML that is safe to show. */
export function renderMarkdown(text) {
  return DOMPurify.sanitize(marked.parse(text || ''), { ADD_ATTR: ['target'] })
}
