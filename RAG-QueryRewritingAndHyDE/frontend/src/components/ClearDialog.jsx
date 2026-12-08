import Icon from './Icon.jsx'

export default function ClearDialog({ cancelRef, onCancel, onClear }) {
  return (
    <div className="modal-backdrop" role="presentation" onMouseDown={onCancel}>
      <div className="confirm-modal" role="dialog" aria-modal="true" aria-labelledby="clear-title" onMouseDown={(event) => event.stopPropagation()}>
        <div className="modal-icon"><Icon name="alert" size={22} /></div>
        <h2 id="clear-title">Start a new conversation?</h2>
        <p>This clears the current conversation and its memory from this session.</p>
        <div className="modal-actions"><button ref={cancelRef} className="secondary-button" onClick={onCancel}>Cancel</button><button className="primary-button" onClick={onClear}>Clear conversation</button></div>
      </div>
    </div>
  )
}
