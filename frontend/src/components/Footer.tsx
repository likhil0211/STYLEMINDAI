import { Link } from 'react-router-dom'
import Logo from './Logo'

export default function Footer() {
  return (
    <footer className="mt-24 bg-charcoal text-ivory/80">
      <div className="container-x grid gap-10 py-14 md:grid-cols-4">
        <div className="md:col-span-2">
          <div className="text-ivory"><Logo light /></div>
          <p className="mt-4 max-w-sm text-sm leading-relaxed">Upload an outfit photo, find similar pieces in rupees. Product data comes only from the catalogue configured on this deployment.</p>
        </div>
        <div>
          <p className="eyebrow !text-ivory/50">Explore</p>
          <ul className="mt-4 space-y-2 text-sm">
            <li><Link className="hover:text-white" to="/search">Search by photo or text</Link></li>
            <li><Link className="hover:text-white" to="/assistant">Ask STYLEMIND</Link></li>
            <li><Link className="hover:text-white" to="/wishlist">Saved finds</Link></li>
          </ul>
        </div>
        <div>
          <p className="eyebrow !text-ivory/50">Good to know</p>
          <ul className="mt-4 space-y-2 text-sm">
            <li><a className="hover:text-white" href="/#how-it-works">How it works</a></li>
            <li><a className="hover:text-white" href="/#status">What is running</a></li>
            <li><a className="hover:text-white" href="/#faq">FAQ</a></li>
          </ul>
        </div>
      </div>
      <div className="border-t border-ivory/10 py-5 text-center text-xs text-ivory/50">© {new Date().getFullYear()} STYLEMIND AI. Independent project; not affiliated with any retailer.</div>
    </footer>
  )
}
