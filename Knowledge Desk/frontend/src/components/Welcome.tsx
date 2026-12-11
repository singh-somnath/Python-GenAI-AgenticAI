// Shows the empty-chat introduction and clickable suggested questions.
import React from 'react'
import Icon from './Icon'

const suggestions = [
  'Summarize the main topics in the documents',
  'What information is available about this topic?',
  'Which document should I read first?',
]

export default function Welcome({ onSelectSuggestion }: { onSelectSuggestion: (suggestion: string) => void }) {
  return (
    <div className="welcome">
      <div className="welcome-icon"><Icon name="spark" size={30} /></div>
      <span className="welcome-kicker">YOUR KNOWLEDGE, ONE QUESTION AWAY</span>
      <h2>Find answers in your documents.</h2>
      <p>Ask a question, explore a topic, or continue with a follow-up. Answers include the sources used.</p>
      <div className="suggestions" aria-label="Suggested questions">
        {suggestions.map((suggestion) => (
          <button key={suggestion} onClick={() => onSelectSuggestion(suggestion)}>
            <Icon name="spark" size={16} /><span>{suggestion}</span><Icon name="arrow" size={16} />
          </button>
        ))}
      </div>
    </div>
  )
}
