import { useEffect, useRef, useState } from 'react'
import Sidebar from './components/Sidebar.jsx'
import Header from './components/Header.jsx'
import ErrorBanner from './components/ErrorBanner.jsx'
import Conversation from './components/Conversation.jsx'
import Composer from './components/Composer.jsx'
import ClearDialog from './components/ClearDialog.jsx'
import { sourceLabel } from './components/sourceLabel.js'

async function readResponse(response) {
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    throw new Error(body.detail || 'Something went wrong. Please try again.')
  }
  return response.json()
}

export default function App() {
  const [history, setHistory] = useState([])
  const [question, setQuestion] = useState('')
  const [busy, setBusy] = useState(false)
  const [loading, setLoading] = useState(true)
  const [connected, setConnected] = useState(false)
  const [error, setError] = useState('')
  const [confirmClear, setConfirmClear] = useState(false)
  const [menuOpen, setMenuOpen] = useState(false)
  const [copiedIndex, setCopiedIndex] = useState(null)
  const bottomRef = useRef(null)
  const inputRef = useRef(null)
  const cancelRef = useRef(null)

  async function loadHistory() {
    setLoading(true)
    setError('')
    try {
      const response = await fetch('/api/history')
      setHistory(await readResponse(response))
      setConnected(true)
    } catch {
      setConnected(false)
      setError('Could not connect to the assistant. Start the Python API, then try again.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { loadHistory() }, [])
  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [history, busy])
  useEffect(() => {
    if (confirmClear) cancelRef.current?.focus()
  }, [confirmClear])
  useEffect(() => {
    function closeOnEscape(event) {
      if (event.key === 'Escape') {
        setConfirmClear(false)
        setMenuOpen(false)
      }
    }
    window.addEventListener('keydown', closeOnEscape)
    return () => window.removeEventListener('keydown', closeOnEscape)
  }, [])

  async function sendQuestion(event) {
    event?.preventDefault()
    const text = question.trim()
    if (!text || busy) return
    setBusy(true)
    setError('')
    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: text }),
      })
      const turn = await readResponse(response)
      setHistory((previous) => [...previous, turn])
      setQuestion('')
      setConnected(true)
      inputRef.current?.focus()
    } catch (problem) {
      setError(problem.message)
      if (problem instanceof TypeError) setConnected(false)
    } finally {
      setBusy(false)
    }
  }

  async function clearConversation() {
    setConfirmClear(false)
    setError('')
    try {
      const response = await fetch('/api/reset', { method: 'POST' })
      await readResponse(response)
      setHistory([])
      setQuestion('')
      setMenuOpen(false)
      inputRef.current?.focus()
    } catch (problem) {
      setError(problem.message)
      if (problem instanceof TypeError) setConnected(false)
    }
  }

  async function copyAnswer(answer, index) {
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
        history={history}
        sources={allSources}
        busy={busy}
        menuOpen={menuOpen}
        onCloseMenu={() => setMenuOpen(false)}
        onNewConversation={() => setConfirmClear(true)}
      />
      <div className="main-column">
        <Header connected={connected} loading={loading} onOpenMenu={() => setMenuOpen(true)} />
        <ErrorBanner message={error} connected={connected} onRetry={loadHistory} onDismiss={() => setError('')} />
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
        <Composer question={question} busy={busy} inputRef={inputRef} onQuestionChange={setQuestion} onSend={sendQuestion} />
      </div>
      {confirmClear && <ClearDialog cancelRef={cancelRef} onCancel={() => setConfirmClear(false)} onClear={clearConversation} />}
    </div>
  )
}
