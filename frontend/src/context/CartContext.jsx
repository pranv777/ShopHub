import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import api from '@/lib/api'
import { useAuth } from './AuthContext'

const CartContext = createContext(null)
const EMPTY = { items: [], total: 0, count: 0 }

export function CartProvider({ children }) {
  const { user } = useAuth()
  const [cart, setCart] = useState(EMPTY)
  const isCustomer = user?.role === 'user'

  const refreshCart = useCallback(async () => {
    if (!isCustomer) {
      setCart(EMPTY)
      return
    }
    const { data } = await api.get('/cart')
    setCart(data)
  }, [isCustomer])

  useEffect(() => {
    refreshCart().catch(() => setCart(EMPTY))
  }, [refreshCart])

  const addToCart = useCallback(async (productId, quantity = 1) => {
    const { data } = await api.post('/cart/items', { product_id: productId, quantity })
    setCart(data)
  }, [])

  const updateQuantity = useCallback(async (productId, quantity) => {
    const { data } = await api.put(`/cart/items/${productId}`, { quantity })
    setCart(data)
  }, [])

  const removeFromCart = useCallback(async (productId) => {
    const { data } = await api.delete(`/cart/items/${productId}`)
    setCart(data)
  }, [])

  const value = useMemo(
    () => ({ cart, refreshCart, addToCart, updateQuantity, removeFromCart }),
    [cart, refreshCart, addToCart, updateQuantity, removeFromCart],
  )
  return <CartContext.Provider value={value}>{children}</CartContext.Provider>
}

export function useCart() {
  const ctx = useContext(CartContext)
  if (!ctx) throw new Error('useCart must be used inside CartProvider')
  return ctx
}
