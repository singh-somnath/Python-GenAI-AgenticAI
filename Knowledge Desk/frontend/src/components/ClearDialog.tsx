// Confirms conversation reset and manages keyboard focus inside the dialog.
import React, { useEffect, useRef } from 'react'
import type { KeyboardEvent, RefObject } from 'react'
import Icon from './Icon'

interface ClearDialogProps { cancelRef: RefObject<HTMLButtonElement | null>; onCancel: () => void; onClear: () => void }

export default function ClearDialog({ cancelRef, onCancel, onClear }: ClearDialogProps) {
  const dialogRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const previouslyFocused = document.activeElement as HTMLElement | null
    cancelRef.current?.focus()
    return () => previouslyFocused?.focus?.()
  }, [cancelRef])

  function keepFocusInDialog(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key !== 'Tab') return

    const buttons = dialogRef.current?.querySelectorAll<HTMLButtonElement>('button:not(:disabled)')
    if (!buttons?.length) {
      event.preventDefault()
      return
    }

    const first = buttons[0]
    const last = buttons[buttons.length - 1]
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault()
      last.focus()
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault()
      first.focus()
    }
  }

  return (
    <div className="modal-backdrop" role="presentation" onMouseDown={onCancel}>
      <div ref={dialogRef} className="confirm-modal" role="dialog" aria-modal="true" aria-labelledby="clear-title" onKeyDown={keepFocusInDialog} onMouseDown={(event) => event.stopPropagation()}>
        <div className="modal-icon"><Icon name="alert" size={22} /></div>
        <h2 id="clear-title">Clear this conversation?</h2>
        <p>This removes its saved messages and citations from this browser. Other conversations stay saved.</p>
        <div className="modal-actions"><button ref={cancelRef} className="secondary-button" onClick={onCancel}>Cancel</button><button className="primary-button" onClick={onClear}>Clear conversation</button></div>
      </div>
    </div>
  )
}
