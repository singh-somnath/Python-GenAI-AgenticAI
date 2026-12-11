// Owns chat state, browser persistence, and API calls for the workspace.
import React, { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import Sidebar from './components/Sidebar'
import Header from './components/Header'
import ErrorBanner from './components/ErrorBanner'
import Conversation from './components/Conversation'
import Composer from './components/Composer'
import ClearDialog from './components/ClearDialog'
import { sourceLabel } from './components/sourceLabel'
import type { ChatRequest, Conversation as SavedConversation, ConversationTurn } from './types'
import {
  createConversation,
  listConversations,
  saveConversation,
} from './services/conversationStore'

interface HealthResponse {
  status: string
  max_history_turns: number
}

async function readResponse<T = unknown>(response: Response): Promise<T> {
  if (!response.ok) {
    const body: unknown = await response.json().catch(() => ({}))
    const detail = typeof body === 'object' && body !== null && 'detail' in body && typeof body.detail === 'string' ? body.detail : null
    throw new Error(detail || 'Something went wrong. Please try again.')
  }
  return response.json() as Promise<T>
}

export default function App() {
  const [conversations, setConversations] = useState<SavedConversation[]>([])
  const [activeConversationId, setActiveConversationId] = useState('')
  const [question, setQuestion] = useState('')
  const [busy, setBusy] = useState(false)
  const [loading, setLoading] = useState(true)
  const [connected, setConnected] = useState(false)
  const [maxHistoryTurns, setMaxHistoryTurns] = useState(8)
  const [historyLimitLoaded, setHistoryLimitLoaded] = useState(false)
  const [error, setError] = useState('')
  const [confirmClear, setConfirmClear] = useState(false)
  const [menuOpen, setMenuOpen] = useState(false)
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null)
  const bottomRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)
  const cancelRef = useRef<HTMLButtonElement>(null)

  const activeConversation = conversations.find(
    (conversation) => conversation.id === activeConversationId,
  )
  const history = activeConversation?.turns || []

  async function loadConversations(): Promise<void> {
    setLoading(true)
    try {
      const saved = await listConversations()
      setConversations(saved)
      setActiveConversationId(saved[0]?.id || '')
    } catch {
      setError('Could not load saved conversations from this browser.')
    } finally {
      setLoading(false)
    }
  }

  async function checkConnection(): Promise<void> {
    try {
      const health = await readResponse<HealthResponse>(await fetch('/api/health'))
      if (!Number.isInteger(health.max_history_turns) || health.max_history_turns < 1) {
        throw new Error('The API returned an invalid conversation history limit.')
      }
      setMaxHistoryTurns(health.max_history_turns)
      setHistoryLimitLoaded(true)
      setConnected(true)
      setError('')
    } catch (problem) {
      setHistoryLimitLoaded(true)
      setConnected(false)
      setError(problem instanceof TypeError
        ? 'Could not connect to the assistant. Start the Python API, then try again.'
        : problem instanceof Error ? problem.message : 'Could not connect to the assistant.')
    }
  }

  useEffect(() => {
    loadConversations()
    checkConnection()
  }, [])
  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [history, busy])
  useEffect(() => {
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        setConfirmClear(false)
        setMenuOpen(false)
      }
    }
    window.addEventListener('keydown', closeOnEscape)
    return () => window.removeEventListener('keydown', closeOnEscape)
  }, [])

  async function startConversation(): Promise<void> {
    if (busy) return
    try {
      const conversation = await createConversation()
      await saveConversation(conversation)
      setConversations((previous) => [conversation, ...previous])
      setActiveConversationId(conversation.id)
      setQuestion('')
      setMenuOpen(false)
      inputRef.current?.focus()
    } catch {
      setError('Could not save a new conversation in this browser.')
    }
  }

  async function clearConversation(): Promise<void> {
    if (!activeConversation) return
    const cleared = {
      ...activeConversation,
      title: 'New conversation',
      updatedAt: new Date().toISOString(),
      turns: [],
    }
    setConfirmClear(false)
    setConversations((previous) => [
      cleared,
      ...previous.filter((item) => item.id !== cleared.id),
    ])
    try {
      await saveConversation(cleared)
      setQuestion('')
      inputRef.current?.focus()
    } catch {
      setError('The conversation was cleared on screen but could not be saved in the browser.')
    }
  }

  function selectConversation(conversationId: string): void {
    if (busy) return
    setActiveConversationId(conversationId)
    setQuestion('')
    setMenuOpen(false)
  }

  async function sendQuestion(event?: FormEvent<HTMLFormElement>): Promise<void> {
    event?.preventDefault()
    const text = question.trim()
    if (!text || busy) return

    setBusy(true)
    setError('')
    try {
      let conversation: SavedConversation | undefined = activeConversation
      if (!conversation) {
        conversation = await createConversation()
        await saveConversation(conversation)
        const created = conversation
        setConversations((previous) => [created, ...previous])
        setActiveConversationId(conversation.id)
      }

      const request: ChatRequest = {
        conversation_id: conversation.id,
        question: text,
        history: conversation.turns.slice(-maxHistoryTurns).map(({ question: priorQuestion, answer }) => ({
          question: priorQuestion,
          answer,
        })),
      }
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(request),
      })
      const turn = await readResponse<ConversationTurn>(response)
      const updated = {
        ...conversation,
        title: conversation.turns.length ? conversation.title : text.slice(0, 60),
        updatedAt: new Date().toISOString(),
        turns: [...conversation.turns, turn],
      }

      setConversations((previous) => [
        updated,
        ...previous.filter((item) => item.id !== updated.id),
      ])
      setConnected(true)
      setQuestion('')
      inputRef.current?.focus()
      try {
        await saveConversation(updated)
      } catch {
        setError('The answer arrived, but this conversation could not be saved in the browser.')
      }
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : 'Something went wrong. Please try again.')
      if (problem instanceof TypeError) setConnected(false)
    } finally {
      setBusy(false)
    }
  }

  async function copyAnswer(answer: string, index: number): Promise<void> {
    try {
      await navigator.clipboard.writeText(answer)
      setCopiedIndex(index)
      window.setTimeout(() => setCopiedIndex(null), 2000)
    } catch {
      setError('Could not copy the answer. Please select the text and copy it manually.')
    }
  }

  const allSources = [...new Map(
    history.flatMap((turn) => turn.sources || []).map((source) => [sourceLabel(source), source]),
  ).values()]

  return (
    <div className="shell">
      <Sidebar
        conversations={conversations}
        activeConversationId={activeConversationId}
        sources={allSources}
        busy={busy || loading}
        menuOpen={menuOpen}
        onCloseMenu={() => setMenuOpen(false)}
        onNewConversation={startConversation}
        onSelectConversation={selectConversation}
        onClearConversation={() => setConfirmClear(true)}
      />
      <div className="main-column">
        <Header connected={connected} loading={loading} onOpenMenu={() => setMenuOpen(true)} />
        <ErrorBanner message={error} connected={connected} onRetry={checkConnection} onDismiss={() => setError('')} />
        <Conversation
          loading={loading}
          history={history}
          busy={busy}
          question={question}
          copiedIndex={copiedIndex}
          bottomRef={bottomRef}
          onSelectSuggestion={(suggestion) => { setQuestion(suggestion); inputRef.current?.focus() }}
          onCopy={copyAnswer}
        />
        <Composer question={question} busy={busy || loading || !historyLimitLoaded} inputRef={inputRef} onQuestionChange={setQuestion} onSend={sendQuestion} />
      </div>
      {confirmClear && <ClearDialog cancelRef={cancelRef} onCancel={() => setConfirmClear(false)} onClear={clearConversation} />}
    </div>
  )
}
