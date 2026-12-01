import { Link } from 'react-router-dom'

export default function NotFound() {
  return <div className="container-x py-24 text-center"><p className="eyebrow">404</p><h1 className="mt-2 text-5xl">Page not found</h1><Link to="/" className="btn btn-primary mt-8">Back to home</Link></div>
}
