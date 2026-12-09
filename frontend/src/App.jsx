import { Route, Routes } from 'react-router-dom'
import Navbar from '@/components/Navbar'
import ProtectedRoute from '@/components/ProtectedRoute'
import AdminUsers from '@/pages/AdminUsers'
import Cart from '@/pages/Cart'
import Login from '@/pages/Login'
import ManageProducts from '@/pages/ManageProducts'
import NotFound from '@/pages/NotFound'
import Orders from '@/pages/Orders'
import ProductForm from '@/pages/ProductForm'
import Products from '@/pages/Products'
import Register from '@/pages/Register'
import Wishlist from '@/pages/Wishlist'

const SELLERS = ['admin', 'sales']

export default function App() {
  return (
    <div className="min-h-screen">
      <Navbar />
      <main className="container py-6">
        <Routes>
          <Route path="/" element={<Products />} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />

          <Route
            path="/cart"
            element={
              <ProtectedRoute roles={['user']}>
                <Cart />
              </ProtectedRoute>
            }
          />
          <Route
            path="/wishlist"
            element={
              <ProtectedRoute roles={['user']}>
                <Wishlist />
              </ProtectedRoute>
            }
          />
          <Route
            path="/orders"
            element={
              <ProtectedRoute>
                <Orders />
              </ProtectedRoute>
            }
          />

          <Route
            path="/manage/products"
            element={
              <ProtectedRoute roles={SELLERS}>
                <ManageProducts />
              </ProtectedRoute>
            }
          />
          <Route
            path="/manage/products/new"
            element={
              <ProtectedRoute roles={SELLERS}>
                <ProductForm />
              </ProtectedRoute>
            }
          />
          <Route
            path="/manage/products/:id/edit"
            element={
              <ProtectedRoute roles={SELLERS}>
                <ProductForm />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/users"
            element={
              <ProtectedRoute roles={['admin']}>
                <AdminUsers />
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </main>
    </div>
  )
}
