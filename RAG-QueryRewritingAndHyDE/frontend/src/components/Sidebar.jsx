import Icon from './Icon.jsx'
import { sourceLabel } from './sourceLabel.js'

export default function Sidebar({ history, sources, busy, menuOpen, onCloseMenu, onNewConversation }) {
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
          <div className="side-item active"><Icon name="chat" size={18} /><span>Conversation</span><em>{history.length}</em></div>
          <button className="side-item side-button" onClick={onNewConversation} disabled={busy || history.length === 0}>
            <Icon name="plus" size={18} /><span>New conversation</span>
          </button>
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
          <div><strong>Local workspace</strong><span>Source files stay on this computer</span></div>
        </div>
      </aside>
    </>
  )
}
