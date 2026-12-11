// Displays the workspace title, mobile menu button, and API connection status.
import React from 'react'
import Icon from './Icon'

interface HeaderProps { connected: boolean; loading: boolean; onOpenMenu: () => void }

export default function Header({ connected, loading, onOpenMenu }: HeaderProps) {
  return (
    <header className="topbar">
      <div className="topbar-title">
        <button className="icon-button menu-button" aria-label="Open menu" onClick={onOpenMenu}><Icon name="menu" size={21} /></button>
        <div className="title-icon"><Icon name="chat" size={19} /></div>
        <div><span className="eyebrow">YOUR WORKSPACE</span><h1>Document Assistant</h1></div>
      </div>
      <div className={'connection ' + (connected ? 'online' : 'offline')} role="status">
        <span className="connection-dot" />{loading ? 'Connecting' : connected ? 'Ready to answer' : 'API offline'}
      </div>
    </header>
  )
}
