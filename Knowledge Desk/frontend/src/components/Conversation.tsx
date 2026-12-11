// Renders the welcome state or chat turns, including each answer's citations.
import React from 'react'
import type { RefObject } from 'react'
import type { ConversationTurn, Source } from '../types'
import Icon from './Icon'
import Welcome from './Welcome'
import { sourceLabel } from './sourceLabel'

function AnswerSources({ sources }: { sources: Source[] }) {
  if (!sources?.length) return null
  return (
    <div className="answer-sources">
      <div className="answer-sources-heading"><Icon name="file" size={16} /> Sources <span>{sources.length}</span></div>
      <div className="source-chips">{sources.map((source, index) => (
        <span className="source-chip" key={source.chunk_id + '-' + index} title={source.chunk_id || sourceLabel(source)}>
          <Icon name="file" size={14} />{source.citation_number && `[${source.citation_number}] `}{sourceLabel(source)}
        </span>
      ))}</div>
    </div>
  )
}

function MessagePair({ turn, index, copiedIndex, onCopy }: { turn: ConversationTurn; index: number; copiedIndex: number | null; onCopy: (answer: string, index: number) => void }) {
  return (
    <div className="message-pair">
      <div className="user-message"><span className="message-label">YOU</span><p>{turn.question}</p></div>
      <article className="assistant-message">
        <div className="assistant-heading"><span className="assistant-avatar"><Icon name="spark" size={17} /></span><strong>Document Assistant</strong></div>
        <p className="answer-text">{turn.answer}</p>
        <AnswerSources sources={turn.sources} />
        <div className="answer-actions">
          <button onClick={() => onCopy(turn.answer, index)} aria-label={'Copy answer ' + (index + 1)}>
            <Icon name={copiedIndex === index ? 'check' : 'copy'} size={15} />
            {copiedIndex === index ? 'Copied' : 'Copy answer'}
          </button>
        </div>
      </article>
    </div>
  )
}

function PendingMessage({ question }: { question: string }) {
  return (
    <div className="message-pair pending">
      <div className="user-message"><span className="message-label">YOU</span><p>{question.trim()}</p></div>
      <div className="assistant-message thinking" role="status">
        <span className="assistant-avatar"><Icon name="spark" size={17} /></span>
        <span className="thinking-dots"><i /><i /><i /></span>
        <span>Searching your documents…</span>
      </div>
    </div>
  )
}

interface ConversationProps { loading: boolean; history: ConversationTurn[]; busy: boolean; question: string; copiedIndex: number | null; bottomRef: RefObject<HTMLDivElement | null>; onSelectSuggestion: (suggestion: string) => void; onCopy: (answer: string, index: number) => void }

export default function Conversation({ loading, history, busy, question, copiedIndex, bottomRef, onSelectSuggestion, onCopy }: ConversationProps) {
  return (
    <main className="chat-area" aria-label="Conversation">
      {loading ? (
        <div className="loading-state" role="status"><span className="spinner" />Loading conversation…</div>
      ) : history.length === 0 && !busy ? (
        <Welcome onSelectSuggestion={onSelectSuggestion} />
      ) : (
        <div className="messages" role="log" aria-label="Conversation messages" aria-relevant="additions">
          {history.map((turn, index) => (
            <MessagePair key={index} turn={turn} index={index} copiedIndex={copiedIndex} onCopy={onCopy} />
          ))}
          {busy && <PendingMessage question={question} />}
          <div ref={bottomRef} />
        </div>
      )}
    </main>
  )
}
