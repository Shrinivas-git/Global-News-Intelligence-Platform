interface FooterProps {
  sources: string[]
  onSubscribe: () => void
  onAdvertise: () => void
}

function Footer({ sources, onSubscribe, onAdvertise }: FooterProps) {
  return (
    <footer className="footer">
      <div>
        <img src="/favicon.svg" alt="" width="36" height="36" />
        <h3>Orbivect</h3>
        <p>Live headlines from around the world, on one map.</p>
      </div>
      <div>
        <h3>Daily email</h3>
        <p>Free news on the topics and places you pick.</p>
        <button type="button" className="footer-button" onClick={onSubscribe}>
          Subscribe
        </button>
      </div>
      <div>
        <h3>Advertise</h3>
        <p>Ads and promotions: reach our readers.</p>
        <button type="button" className="footer-button" onClick={onAdvertise}>
          Contact us
        </button>
      </div>
      <div>
        <h3>Sources</h3>
        <p>
          {sources.length === 0
            ? 'Loading…'
            : `${sources.length} publishers, including ${['BBC', 'Al Jazeera', 'The Guardian', 'DW', 'France 24', 'NPR', 'UN News', 'The Hindu']
                .filter((name) => sources.includes(name))
                .join(', ')}.`}
        </p>
      </div>
      <div>
        <h3>Good to know</h3>
        <p>
          Headlines and articles belong to their publishers. We link to the
          original. Countries and categories are picked automatically and can be
          wrong. Public headlines are sent to Groq for AI sorting and summaries. Map data: Natural Earth. Disaster data: USGS and NASA EONET. Elections and history: Wikipedia.
        </p>
      </div>
      <div>
        <h3>Privacy</h3>
        <p>
          If you subscribe, we store your email, topics and place only to send your
          updates. Unsubscribing deletes them. Your filters and quiz score are
          saved in this browser. Live TV connects to YouTube only when you pick a
          channel. Story pictures load from the publishers’ own sites. On iPhone, use Share → Add to Home Screen to install.
        </p>
      </div>
      <p className="footer-line">© {new Date().getFullYear()} Orbivect</p>
    </footer>
  )
}

export default Footer
