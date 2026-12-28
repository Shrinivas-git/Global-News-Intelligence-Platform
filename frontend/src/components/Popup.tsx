import { useEffect, useRef } from 'react'

/** A form on top of the page. Closes with ×, Escape or a click outside it. */
function Popup({ children, onClose }: { children: React.ReactNode; onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    if (!dialog.current?.open) dialog.current?.showModal()
  }, [])

  return (
    <dialog
      ref={dialog}
      className="popup"
      onClose={onClose}
      // The dialog itself is only hit by clicks on the dimmed area around it.
      onMouseDown={(event) => event.target === dialog.current && dialog.current.close()}
    >
      <div>
        <button
          type="button"
          className="popup-close"
          aria-label="Close"
          onClick={() => dialog.current?.close()}
        >
          ×
        </button>
        {children}
      </div>
    </dialog>
  )
}

export default Popup
