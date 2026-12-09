import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import api from '@/lib/api'
import { useAuth } from './AuthContext'

const WishlistContext = createContext(null)

export function WishlistProvider({ children }) {
  const { user } = useAuth()
  const [items, setItems] = useState([])
  const isCustomer = user?.role === 'user'

  useEffect(() => {
    if (!isCustomer) {
      setItems([])
      return
    }
    api
      .get('/wishlist')
      .then((res) => setItems(res.data))
      .catch(() => setItems([]))
  }, [isCustomer])

  const isWishlisted = useCallback((id) => items.some((p) => p.id === id), [items])

  const toggleWishlist = useCallback(
    async (productId) => {
      const exists = items.some((p) => p.id === productId)
      const { data } = exists
        ? await api.delete(`/wishlist/${productId}`)
        : await api.post(`/wishlist/${productId}`)
      setItems(data)
      return !exists
    },
    [items],
  )

  const value = useMemo(
    () => ({ items, isWishlisted, toggleWishlist }),
    [items, isWishlisted, toggleWishlist],
  )
  return <WishlistContext.Provider value={value}>{children}</WishlistContext.Provider>
}

export function useWishlist() {
  const ctx = useContext(WishlistContext)
  if (!ctx) throw new Error('useWishlist must be used inside WishlistProvider')
  return ctx
}
