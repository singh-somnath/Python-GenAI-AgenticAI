// Provides the question textarea and send control for submitting chat messages.
import React from 'react'
import type { KeyboardEvent, RefObject } from 'react'
import Icon from './Icon'

interface ComposerProps { question: string; busy: boolean; inputRef: RefObject<HTMLTextAreaElement | null>; onQuestionChange: (value: string) => void; onSend: () => void }

export default function Composer({ question, busy, inputRef, onQuestionChange, onSend }: ComposerProps) {
  return (
    <div className="composer-wrap">
      <form className="composer" onSubmit={onSend}>
        <label htmlFor="question">Ask your documents</label>
        <div className="composer-input">
          <textarea id="question" ref={inputRef} rows={2} value={question} disabled={busy}
            onChange={(event) => onQuestionChange(event.target.value)}
            onKeyDown={(event: KeyboardEvent<HTMLTextAreaElement>) => {
              if (event.key === 'Enter' && !event.shiftKey) {
                event.preventDefault()
                event.currentTarget.form?.requestSubmit()
              }
            }}
            placeholder="Type your question here…" />
          <button className="send-button" type="submit" disabled={!question.trim() || busy} aria-label="Send question">
            <Icon name="send" size={18} />
          </button>
        </div>
        <div className="composer-help"><span>Enter to send · Shift + Enter for a new line</span><span>Answers are based on retrieved documents</span></div>
      </form>
    </div>
  )
}
