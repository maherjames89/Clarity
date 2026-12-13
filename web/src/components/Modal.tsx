// The popup used by the email draft. Esc and the close button close it, focus moves in and comes back, Tab
// stays inside, and the page behind doesn't scroll.
import { useEffect, useId, useRef, type ReactNode } from 'react'
import { CloseIcon } from './Icons'

export function Modal({
  title,
  eyebrow,
  subtitle,
  onClose,
  children,
}: {
  title: ReactNode
  eyebrow?: ReactNode // small line above the title
  subtitle?: ReactNode // muted line below the title
  onClose: () => void
  children: ReactNode
}) {
  const titleId = useId()
  const dialog = useRef<HTMLDivElement>(null)
  const close = useRef(onClose)
  useEffect(() => {
    close.current = onClose
  })

  useEffect(() => {
    const before = document.activeElement as HTMLElement | null
    const overflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    dialog.current?.focus()
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') close.current()
      if (event.key !== 'Tab' || !dialog.current) return
      const focusable = dialog.current.querySelectorAll<HTMLElement>(
        'a[href], button:not([disabled]), input, textarea, select, [tabindex]:not([tabindex="-1"])',
      )
      if (!focusable.length) return
      const first = focusable[0]
      const last = focusable[focusable.length - 1]
      if (event.shiftKey && (document.activeElement === first || document.activeElement === dialog.current)) {
        last.focus()
        event.preventDefault()
      } else if (!event.shiftKey && document.activeElement === last) {
        first.focus()
        event.preventDefault()
      }
    }
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('keydown', onKey)
      document.body.style.overflow = overflow
      before?.focus()
    }
  }, [])

  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div ref={dialog} className="modal" role="dialog" aria-modal="true" aria-labelledby={titleId} tabIndex={-1}>
        <div className="modal__head">
          <div className="modal__titles">
            {eyebrow && <span style={{ fontSize: 12, fontWeight: 600, color: 'var(--muted)' }}>{eyebrow}</span>}
            <h2 id={titleId} className="h2">
              {title}
            </h2>
            {subtitle && <span style={{ fontSize: 13, color: 'var(--muted)' }}>{subtitle}</span>}
          </div>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="Close">
            <CloseIcon />
          </button>
        </div>
        <div className="modal__body">{children}</div>
      </div>
    </div>
  )
}
