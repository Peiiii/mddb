/**
 * Return keyboard focus to the element that opened local search when the
 * search modal is dismissed (Escape, backdrop, back button, browser back).
 *
 * VitePress 1.6 unmounts the modal without restoring focus, leaving
 * document.activeElement on <body>. This module only observes the DOM:
 *  - it remembers the search trigger (the search button, or whatever was
 *    focused when a keyboard shortcut opened search);
 *  - it classifies how the modal closed; choosing a result counts as
 *    navigation and never moves focus;
 *  - after a dismissal it focuses the trigger only if focus is still
 *    unowned (body), so it never steals focus from anything else.
 */
const MODAL = '.VPLocalSearchBox'
const TRIGGER = '.DocSearch-Button'

type Reason = 'dismiss' | 'navigate' | null

export function installSearchFocusReturn(): void {
  let candidate: HTMLElement | null = null
  let trigger: HTMLElement | null = null
  let reason: Reason = null
  let open = false

  const isOpen = () => document.querySelector(MODAL) !== null
  const focusable = (el: Element | null): el is HTMLElement =>
    el instanceof HTMLElement && el !== document.body && el !== document.documentElement

  // Remember what would open search, before the modal takes focus.
  const remember = (event: Event) => {
    if (isOpen()) return
    const target = event.target instanceof Element ? event.target : null
    const button = target?.closest<HTMLElement>(TRIGGER)
    const active = document.activeElement
    candidate = button ?? (focusable(active) ? active : null)
  }
  document.addEventListener('pointerdown', remember, true)
  document.addEventListener('keydown', remember, true)

  // Classify how an open modal is being closed.
  document.addEventListener(
    'keydown',
    (event) => {
      if (!open) return
      if (event.key === 'Escape') reason = 'dismiss'
      else if (event.key === 'Enter') reason = 'navigate'
    },
    true
  )
  document.addEventListener(
    'click',
    (event) => {
      if (!open || !(event.target instanceof Element)) return
      const target = event.target
      if (target.closest(`${MODAL} a`)) reason = 'navigate'
      else if (target.closest(`${MODAL} .backdrop`) || target.closest(`${MODAL} .back-button`)) reason = 'dismiss'
    },
    true
  )
  window.addEventListener('popstate', () => {
    if (open) reason = 'dismiss'
  })

  new MutationObserver(() => {
    const now = isOpen()
    if (now === open) return
    open = now
    if (now) {
      trigger = candidate
      reason = null
      return
    }
    const restore = reason === 'dismiss' ? trigger : null
    trigger = null
    reason = null
    if (!restore) return
    requestAnimationFrame(() => {
      if (restore.isConnected && !focusable(document.activeElement)) restore.focus({ preventScroll: true })
    })
  }).observe(document.body, { childList: true })
}
