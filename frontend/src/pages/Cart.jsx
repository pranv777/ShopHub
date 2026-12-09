import { Minus, Plus, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { useAuth } from '@/context/AuthContext'
import { useCart } from '@/context/CartContext'
import { useToast } from '@/context/ToastContext'
import api, { getErrorMessage } from '@/lib/api'
import { formatPrice } from '@/lib/utils'

const RAZORPAY_SCRIPT = 'https://checkout.razorpay.com/v1/checkout.js'

function loadRazorpay() {
  return new Promise((resolve, reject) => {
    if (window.Razorpay) return resolve(true)
    const script = document.createElement('script')
    script.src = RAZORPAY_SCRIPT
    script.onload = () => resolve(true)
    script.onerror = () => reject(new Error('Could not load Razorpay checkout'))
    document.body.appendChild(script)
  })
}

export default function Cart() {
  const { user } = useAuth()
  const { cart, updateQuantity, removeFromCart, refreshCart } = useCart()
  const { success, error } = useToast()
  const navigate = useNavigate()
  const [paying, setPaying] = useState(false)

  const run = async (fn) => {
    try {
      await fn()
    } catch (e) {
      error(getErrorMessage(e))
    }
  }

  const checkout = async () => {
    setPaying(true)
    try {
      // 1. Backend prices the cart and creates the Razorpay order
      const { data: order } = await api.post('/payments/create-order')
      await loadRazorpay()

      // 2. Open Razorpay checkout (test mode)
      const rzp = new window.Razorpay({
        key: order.key_id,
        amount: order.amount,
        currency: order.currency,
        name: 'ShopHub',
        description: 'Order payment (test mode)',
        order_id: order.razorpay_order_id,
        prefill: { name: user.name, email: user.email },
        theme: { color: '#4f46e5' },
        handler: async (response) => {
          // 3. Backend verifies the signature, saves the order and clears the cart
          try {
            await api.post('/payments/verify', {
              razorpay_order_id: response.razorpay_order_id,
              razorpay_payment_id: response.razorpay_payment_id,
              razorpay_signature: response.razorpay_signature,
            })
            await refreshCart()
            success('Payment verified — order placed!')
            navigate('/orders')
          } catch (e) {
            error(getErrorMessage(e, 'Payment verification failed'))
          } finally {
            setPaying(false)
          }
        },
        modal: { ondismiss: () => setPaying(false) },
      })
      rzp.on('payment.failed', (resp) => {
        error(resp.error?.description || 'Payment failed')
        setPaying(false)
      })
      rzp.open()
    } catch (e) {
      error(getErrorMessage(e, 'Could not start checkout'))
      setPaying(false)
    }
  }

  if (cart.items.length === 0) {
    return (
      <div className="py-16 text-center">
        <h1 className="text-2xl font-bold">Your cart is empty</h1>
        <Link to="/" className="mt-3 inline-block text-primary underline">
          Continue shopping
        </Link>
      </div>
    )
  }

  return (
    <div className="grid gap-6 lg:grid-cols-3">
      <div className="space-y-3 lg:col-span-2">
        <h1 className="text-2xl font-bold">Shopping Cart</h1>
        {cart.items.map(({ product, quantity, line_total }) => (
          <Card key={product.id}>
            <CardContent className="flex items-center gap-4 p-4">
              {product.image_url && (
                <img
                  src={product.image_url}
                  alt={product.name}
                  className="h-20 w-20 rounded-md object-cover"
                />
              )}
              <div className="flex-1">
                <p className="font-semibold">{product.name}</p>
                <p className="text-sm text-muted-foreground">{formatPrice(product.price)} each</p>
              </div>
              <div className="flex items-center gap-2">
                <Button
                  variant="outline"
                  size="icon"
                  aria-label="Decrease quantity"
                  disabled={quantity <= 1}
                  onClick={() => run(() => updateQuantity(product.id, quantity - 1))}
                >
                  <Minus className="h-4 w-4" />
                </Button>
                <span className="w-8 text-center" aria-label="Quantity">
                  {quantity}
                </span>
                <Button
                  variant="outline"
                  size="icon"
                  aria-label="Increase quantity"
                  disabled={quantity >= 99}
                  onClick={() => run(() => updateQuantity(product.id, quantity + 1))}
                >
                  <Plus className="h-4 w-4" />
                </Button>
              </div>
              <p className="w-24 text-right font-semibold">{formatPrice(line_total)}</p>
              <Button
                variant="ghost"
                size="icon"
                aria-label="Remove item"
                onClick={() => run(() => removeFromCart(product.id))}
              >
                <Trash2 className="h-4 w-4 text-destructive" />
              </Button>
            </CardContent>
          </Card>
        ))}
      </div>

      <Card className="h-fit">
        <CardContent className="space-y-4 p-6">
          <h2 className="text-lg font-semibold">Order summary</h2>
          <div className="flex justify-between text-sm">
            <span>Items</span>
            <span>{cart.count}</span>
          </div>
          <div className="flex justify-between text-lg font-bold">
            <span>Total</span>
            <span>{formatPrice(cart.total)}</span>
          </div>
          <Button className="w-full" size="lg" disabled={paying} onClick={checkout}>
            {paying ? 'Processing…' : 'Pay with Razorpay'}
          </Button>
          <p className="text-xs text-muted-foreground">
            Test mode: use Razorpay&apos;s test card/UPI details. No real money is charged.
          </p>
        </CardContent>
      </Card>
    </div>
  )
}
