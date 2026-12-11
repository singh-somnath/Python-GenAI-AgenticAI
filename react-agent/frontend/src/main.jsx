import React, { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import './style.css';

const example = 'Find the React course. At 2 hours per day, how many days will it take?';

function App() {
  const [messages, setMessages] = useState([]);
  const [trace, setTrace] = useState([]);
  const [input, setInput] = useState(example);
  const [mode, setMode] = useState('connecting');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const end = useRef(null);
  useEffect(() => {
    fetch('/api/health').then(r => { if (!r.ok) throw new Error(); return r.json(); })
      .then(data => setMode(data.mode)).catch(() => { setMode('offline'); setError('Start the Python backend, then reload this page.'); });
  }, []);
  useEffect(() => { end.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages, busy]);

  async function send(event) {
    event.preventDefault();
    if (!input.trim() || busy) return;
    const next = [...messages, { role: 'user', content: input.trim() }];
    setMessages(next); setInput(''); setBusy(true); setError(''); setTrace([]);
    try {
      const response = await fetch('/api/chat', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        // Keep recent complete turns; the backend allows at most 20 messages.
        body: JSON.stringify({ messages: next.slice(-19) }),
        signal: AbortSignal.timeout(420000),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'The request was rejected. Start a new chat or shorten your message.');
      setMessages([...next, { role: 'assistant', content: data.answer }]);
      setTrace(data.trace); setMode(data.mode);
    } catch (err) {
      setError(err.name === 'TimeoutError' ? 'Request timed out. Try a shorter request.' : err.message);
      setMessages(messages); setInput(next.at(-1).content);
    } finally { setBusy(false); }
  }

  return (
    <main>
      <h1>Learning assistant</h1>
      <p className="status">Status: {mode === 'demo' ? 'Scripted demo' : mode === 'openai' ? 'Live AI' : mode}</p>
      {mode === 'demo' && <p>Demo always runs the React course example. Enable OpenAI mode to ask your own questions.</p>}

      <section className="conversation" aria-label="Conversation" aria-live="polite" aria-busy={busy}>
        {!messages.length && <p className="status">Send a message to start.</p>}
        {messages.map((message, index) => (
          <article key={index}>
            <strong>{message.role === 'user' ? 'You' : 'Assistant'}</strong>
            <p className="message-text">{message.content}</p>
          </article>
        ))}
        {busy && <p role="status">Working…</p>}
        <div ref={end} />
      </section>

      {error && <p className="error" role="alert">{error}</p>}

      <form onSubmit={send}>
        <label htmlFor="prompt">Your message</label>
        <textarea
          id="prompt"
          value={input}
          onChange={event => setInput(event.target.value)}
          maxLength={6000}
          rows={3}
          disabled={busy}
        />
        <div className="actions">
          <button type="submit" disabled={busy || !input.trim() || mode === 'offline' || mode === 'connecting'}>
            {busy ? 'Working…' : 'Send'}
          </button>
          <button type="button" disabled={busy} onClick={() => {
            setMessages([]);
            setTrace([]);
            setError('');
            setInput('');
          }}>Clear chat</button>
        </div>
      </form>

      {trace.length > 0 && (
        <details className="trace">
          <summary>View execution log (latest message)</summary>
          {trace.map((item, index) => (
            <div key={index}>
              <p><strong>Step {item.step}: {item.name || item.message}</strong></p>
              {item.kind === 'tool' && (
                <pre>{JSON.stringify({ arguments: item.arguments, result: item.result }, null, 2)}</pre>
              )}
            </div>
          ))}
        </details>
      )}
    </main>
  );
}
createRoot(document.getElementById('root')).render(<App/>);
