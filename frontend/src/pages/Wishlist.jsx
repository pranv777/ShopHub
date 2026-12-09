import { Link } from 'react-router-dom'
import ProductCard from '@/components/ProductCard'
import { useWishlist } from '@/context/WishlistContext'

export default function Wishlist() {
  const { items } = useWishlist()

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">My Wishlist</h1>
      {items.length === 0 ? (
        <p className="text-muted-foreground">
          Nothing saved yet.{' '}
          <Link to="/" className="text-primary underline">
            Browse products
          </Link>
        </p>
      ) : (
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {items.map((p) => (
            <ProductCard key={p.id} product={p} />
          ))}
        </div>
      )}
    </div>
  )
}
