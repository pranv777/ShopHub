import { Heart, LogOut, ShoppingCart, Store } from 'lucide-react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { useAuth } from '@/context/AuthContext'
import { useCart } from '@/context/CartContext'
import { cn } from '@/lib/utils'

const linkClass = ({ isActive }) =>
  cn('text-sm font-medium transition-colors hover:text-primary', isActive && 'text-primary')

export default function Navbar() {
  const { user, logout } = useAuth()
  const { cart } = useCart()
  const navigate = useNavigate()

  const isCustomer = user?.role === 'user'
  const isSeller = user?.role === 'sales' || user?.role === 'admin'

  const handleLogout = () => {
    logout()
    navigate('/')
  }

  return (
    <header className="sticky top-0 z-40 border-b bg-background/95 backdrop-blur">
      <div className="container flex flex-wrap items-center gap-x-6 gap-y-2 py-3">
        <Link to="/" className="flex items-center gap-2 text-lg font-bold text-primary">
          <Store className="h-5 w-5" /> ShopHub
        </Link>

        <nav className="flex flex-1 flex-wrap items-center gap-x-5 gap-y-1">
          <NavLink to="/" end className={linkClass}>
            Products
          </NavLink>
          {isCustomer && (
            <NavLink to="/orders" className={linkClass}>
              My Orders
            </NavLink>
          )}
          {isSeller && (
            <>
              <NavLink to="/manage/products/new" className={linkClass}>
                Add Product
              </NavLink>
              <NavLink to="/manage/products" end className={linkClass}>
                {user.role === 'admin' ? 'All Products' : 'My Products'}
              </NavLink>
              <NavLink to="/orders" className={linkClass}>
                {user.role === 'admin' ? 'Orders & Stats' : 'Orders'}
              </NavLink>
            </>
          )}
          {user?.role === 'admin' && (
            <NavLink to="/admin/users" className={linkClass}>
              Users
            </NavLink>
          )}
        </nav>

        <div className="flex items-center gap-2">
          {isCustomer && (
            <>
              <Button
                variant="ghost"
                size="icon"
                onClick={() => navigate('/wishlist')}
                aria-label="Wishlist"
              >
                <Heart className="h-5 w-5" />
              </Button>
              <Button
                variant="ghost"
                size="icon"
                className="relative"
                onClick={() => navigate('/cart')}
                aria-label="Cart"
              >
                <ShoppingCart className="h-5 w-5" />
                {cart.count > 0 && (
                  <span
                    data-testid="cart-count"
                    className="absolute -right-1 -top-1 flex h-5 min-w-5 items-center justify-center rounded-full bg-primary px-1 text-xs text-primary-foreground"
                  >
                    {cart.count}
                  </span>
                )}
              </Button>
            </>
          )}
          {user ? (
            <>
              <span className="hidden text-sm sm:inline">{user.name}</span>
              <Badge variant="secondary" className="capitalize">
                {user.role === 'sales' ? 'sales person' : user.role}
              </Badge>
              <Button variant="outline" size="sm" onClick={handleLogout}>
                <LogOut className="h-4 w-4" /> Logout
              </Button>
            </>
          ) : (
            <>
              <Button variant="ghost" size="sm" onClick={() => navigate('/login')}>
                Login
              </Button>
              <Button size="sm" onClick={() => navigate('/register')}>
                Sign up
              </Button>
            </>
          )}
        </div>
      </div>
    </header>
  )
}
