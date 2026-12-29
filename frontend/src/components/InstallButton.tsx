import { useEffect, useState } from 'react'

interface InstallEvent extends Event {
  prompt: () => Promise<void>
}

// Shown only when the browser says the site can be installed.
function InstallButton() {
  const [offer, setOffer] = useState<InstallEvent>()

  useEffect(() => {
    const keep = (event: Event) => {
      event.preventDefault()
      setOffer(event as InstallEvent)
    }
    const done = () => setOffer(undefined)
    window.addEventListener('beforeinstallprompt', keep)
    window.addEventListener('appinstalled', done)
    return () => {
      window.removeEventListener('beforeinstallprompt', keep)
      window.removeEventListener('appinstalled', done)
    }
  }, [])

  if (!offer) return null
  return (
    <button
      type="button"
      className="status-chip"
      onClick={() => {
        void offer.prompt()
        setOffer(undefined) // the browser allows one prompt per offer
      }}
    >
      ⤓ Install app
    </button>
  )
}

export default InstallButton
