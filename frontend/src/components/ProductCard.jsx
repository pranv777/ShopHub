import { Heart, ShoppingCart } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardFooter } from '@/components/ui/card'
import { useAuth } from '@/context/AuthContext'
import { useCart } from '@/context/CartContext'
import { useToast } from '@/context/ToastContext'
import { useWishlist } from '@/context/WishlistContext'
import { getErrorMessage } from '@/lib/api'
import { cn, formatPrice } from '@/lib/utils'

export default function ProductCard({ product }) {
  const { user } = useAuth()
  const { addToCart } = useCart()
  const { isWishlisted, toggleWishlist } = useWishlist()
  const { success, error } = useToast()
  const navigate = useNavigate()

  const canShop = !user || user.role === 'user'
  const wished = isWishlisted(product.id)

  const guard = async (action, okMessage) => {
    if (!user) return navigate('/login')
    try {
      const result = await action()
      success(typeof okMessage === 'function' ? okMessage(result) : okMessage)
    } catch (e) {
      error(getErrorMessage(e))
    }
  }

  return (
    <Card className="flex flex-col overflow-hidden">
      <div className="aspect-[4/3] bg-muted">
        {product.image_url ? (
          <img
            src={product.image_url}
            alt={product.name}
            loading="lazy"
            className="h-full w-full object-cover"
          />
        ) : (
          <div className="flex h-full items-center justify-center text-sm text-muted-foreground">
            No image
          </div>
        )}
      </div>
      <CardContent className="flex-1 space-y-2 p-4">
        <Badge variant="secondary">{product.category}</Badge>
        <h3 className="line-clamp-2 font-semibold leading-snug">{product.name}</h3>
        <p className="text-lg font-bold text-primary">{formatPrice(product.price)}</p>
      </CardContent>
      {canShop && (
        <CardFooter className="gap-2 p-4 pt-0">
          <Button
            className="flex-1"
            onClick={() => guard(() => addToCart(product.id), 'Added to cart')}
          >
            <ShoppingCart className="h-4 w-4" /> Add to cart
          </Button>
          <Button
            variant="outline"
            size="icon"
            aria-label={wished ? 'Remove from wishlist' : 'Add to wishlist'}
            onClick={() =>
              guard(
                () => toggleWishlist(product.id),
                (added) => (added ? 'Added to wishlist' : 'Removed from wishlist'),
              )
            }
          >
            <Heart className={cn('h-4 w-4', wished && 'fill-red-500 text-red-500')} />
          </Button>
        </CardFooter>
      )}
    </Card>
  )
}
