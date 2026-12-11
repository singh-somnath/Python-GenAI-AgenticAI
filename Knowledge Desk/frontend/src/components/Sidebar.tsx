// Renders saved conversations, new-chat navigation, and sources for the active chat.
import React from 'react'
import type { Conversation, Source } from '../types'
import Icon from './Icon'
import { sourceLabel } from './sourceLabel'

interface SidebarProps { conversations: Conversation[]; activeConversationId: string; sources: Source[]; busy: boolean; menuOpen: boolean; onCloseMenu: () => void; onNewConversation: () => void; onSelectConversation: (id: string) => void; onClearConversation: () => void }

export default function Sidebar({ conversations, activeConversationId, sources, busy, menuOpen, onCloseMenu, onNewConversation, onSelectConversation, onClearConversation }: SidebarProps) {
  return (
    <>
      {menuOpen && <button className="mobile-scrim" aria-label="Close menu" onClick={onCloseMenu} />}
      <aside className={'sidebar ' + (menuOpen ? 'sidebar-open' : '')} aria-label="Workspace navigation">
        <div className="brand">
          <span className="brand-mark"><Icon name="spark" size={23} /></span>
          <span><strong>Knowledge Desk</strong><small>DOCUMENT ASSISTANT</small></span>
        </div>
        <div className="side-section">
          <div className="side-label">WORKSPACE</div>
          <button className="side-item side-button" onClick={onNewConversation} disabled={busy}>
            <Icon name="plus" size={18} /><span>New conversation</span>
          </button>
          <button
            className="side-item side-button"
            onClick={onClearConversation}
            disabled={busy || !conversations.find((item) => item.id === activeConversationId)?.turns.length}
          >
            <Icon name="close" size={17} /><span>Clear current conversation</span>
          </button>
        </div>
        <div className="side-section saved-conversations">
          <div className="side-label">YOUR CONVERSATIONS <span>{conversations.length}</span></div>
          {conversations.length ? (
            <div className="conversation-list">
              {conversations.map((conversation) => (
                <button
                  className={'side-item conversation-item ' + (conversation.id === activeConversationId ? 'active' : '')}
                  key={conversation.id}
                  onClick={() => onSelectConversation(conversation.id)}
                  disabled={busy}
                  aria-current={conversation.id === activeConversationId ? 'page' : undefined}
                  title={conversation.title}
                >
                  <Icon name="chat" size={16} />
                  <span>{conversation.title}</span>
                </button>
              ))}
            </div>
          ) : <p className="source-empty">Your saved conversations will appear here.</p>}
        </div>
        <div className="side-section source-section">
          <div className="side-label">SOURCES USED <span>{sources.length}</span></div>
          {sources.length ? (
            <ul className="source-list">
              {sources.map((source) => (
                <li key={sourceLabel(source)} title={sourceLabel(source)}>
                  <Icon name="file" size={16} /><span>{sourceLabel(source)}</span>
                </li>
              ))}
            </ul>
          ) : <p className="source-empty">Sources from answers will appear here.</p>}
        </div>
        <div className="side-footer">
          <div className="status-dot" />
          <div><strong>Browser storage</strong><span>Chats stay in this browser; document context goes to OpenAI</span></div>
        </div>
      </aside>
    </>
  )
}
