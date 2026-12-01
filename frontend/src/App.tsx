import { BrowserRouter, Route, Routes } from 'react-router-dom'
import MainLayout from './layouts/MainLayout'
import Home from './pages/Home'
import Search from './pages/Search'
import Assistant from './pages/Assistant'
import Wishlist from './pages/Wishlist'
import ProductPage from './pages/ProductPage'
import NotFound from './pages/NotFound'
import { ToastProvider } from './hooks/useToast'
import { WishlistProvider } from './hooks/useWishlist'

export default function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <WishlistProvider>
          <Routes>
            <Route element={<MainLayout />}>
              <Route index element={<Home />} />
              <Route path="search" element={<Search />} />
              <Route path="assistant" element={<Assistant />} />
              <Route path="wishlist" element={<Wishlist />} />
              <Route path="product/:id" element={<ProductPage />} />
              <Route path="*" element={<NotFound />} />
            </Route>
          </Routes>
        </WishlistProvider>
      </ToastProvider>
    </BrowserRouter>
  )
}
