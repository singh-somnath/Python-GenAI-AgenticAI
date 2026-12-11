// Shows API or chat errors with retry and dismiss actions.
import React from 'react'
import Icon from './Icon'

interface ErrorBannerProps { message: string; connected: boolean; onRetry: () => void; onDismiss: () => void }

export default function ErrorBanner({ message, connected, onRetry, onDismiss }: ErrorBannerProps) {
  if (!message) return null
  return (
    <div className="error-banner" role="alert">
      <Icon name="alert" size={19} /><span>{message}</span>
      {!connected && <button onClick={onRetry}>Retry connection</button>}
      <button className="icon-button" aria-label="Dismiss error" onClick={onDismiss}><Icon name="close" size={17} /></button>
    </div>
  )
}
