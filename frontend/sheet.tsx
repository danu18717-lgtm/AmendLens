import { useEffect, useRef, type ReactNode } from 'react'
import { X } from 'lucide-react'

export function Sheet({ title, closeLabel, close, children }: {
  title: string
  closeLabel: string
  close: () => void
  children: ReactNode
}) {
  const dialog = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const element = dialog.current
    element?.showModal()
    return () => element?.close()
  }, [])

  return (
    <dialog ref={dialog} className="sheet" aria-labelledby="sheet-title" onClose={close}
      onClick={event => { if (event.target === event.currentTarget) event.currentTarget.close() }}>
      <div className="sheet-body">
        <div className="sheet-handle" aria-hidden="true" />
        <div className="sheet-header">
          <h2 id="sheet-title">{title}</h2>
          <button className="icon-button" type="button" aria-label={closeLabel} autoFocus
            onClick={() => dialog.current?.close()}><X size={20} /></button>
        </div>
        {children}
      </div>
    </dialog>
  )
}
