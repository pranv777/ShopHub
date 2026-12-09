import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Badge } from '@/components/ui/badge'
import { Card, CardContent } from '@/components/ui/card'
import { Select } from '@/components/ui/select'
import { useAuth } from '@/context/AuthContext'
import { useToast } from '@/context/ToastContext'
import api, { getErrorMessage } from '@/lib/api'
import { formatDate, formatPrice } from '@/lib/utils'

const STATUSES = ['paid', 'processing', 'shipped', 'delivered', 'cancelled']
const statusVariant = { paid: 'success', delivered: 'success', cancelled: 'destructive' }

// One page, three role-specific views (each backed by a role-restricted endpoint)
const ENDPOINT = { user: '/orders/my', sales: '/orders/seller', admin: '/orders' }
const TITLE = {
  user: 'My orders',
  sales: 'Orders containing my products',
  admin: 'All orders',
}

function StatCard({ label, value }) {
  return (
    <Card>
      <CardContent className="p-5">
        <p className="text-sm text-muted-foreground">{label}</p>
        <p className="mt-1 text-2xl font-bold">{value}</p>
      </CardContent>
    </Card>
  )
}

export default function Orders() {
  const { user } = useAuth()
  const { success, error } = useToast()
  const [orders, setOrders] = useState([])
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api
      .get(ENDPOINT[user.role])
      .then((res) => setOrders(res.data))
      .catch((e) => error(getErrorMessage(e)))
      .finally(() => setLoading(false))
    if (user.role === 'admin') {
      api
        .get('/orders/stats')
        .then((res) => setStats(res.data))
        .catch(() => setStats(null))
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user.role])

  const changeStatus = async (orderId, status) => {
    try {
      const { data } = await api.patch(`/orders/${orderId}/status`, { status })
      setOrders((list) => list.map((o) => (o.id === orderId ? data : o)))
      success('Order status updated')
    } catch (e) {
      error(getErrorMessage(e))
    }
  }

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">{TITLE[user.role]}</h1>

      {stats && (
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          <StatCard label="Total sales" value={formatPrice(stats.total_sales)} />
          <StatCard label="Total orders" value={stats.total_orders} />
          <StatCard label="Users" value={stats.total_users} />
          <StatCard label="Products" value={stats.total_products} />
        </div>
      )}

      {loading && <p className="text-muted-foreground">Loading…</p>}
      {!loading && orders.length === 0 && (
        <p className="text-muted-foreground">
          No orders yet.{' '}
          {user.role === 'user' && (
            <Link to="/" className="text-primary underline">
              Start shopping
            </Link>
          )}
        </p>
      )}

      <div className="space-y-4">
        {orders.map((order) => (
          <Card key={order.id}>
            <CardContent className="space-y-3 p-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="font-semibold">Order #{order.id}</p>
                  <p className="text-sm text-muted-foreground">{formatDate(order.created_at)}</p>
                  {order.customer_name && (
                    <p className="text-sm">
                      {order.customer_name} ({order.customer_email})
                    </p>
                  )}
                </div>
                <div className="flex items-center gap-3">
                  {user.role === 'admin' ? (
                    <Select
                      className="w-36"
                      value={order.status}
                      aria-label={`Status for order ${order.id}`}
                      onChange={(e) => changeStatus(order.id, e.target.value)}
                    >
                      {STATUSES.map((s) => (
                        <option key={s} value={s}>
                          {s}
                        </option>
                      ))}
                    </Select>
                  ) : (
                    <Badge variant={statusVariant[order.status] || 'warning'}>{order.status}</Badge>
                  )}
                  <p className="text-lg font-bold">{formatPrice(order.total_amount)}</p>
                </div>
              </div>
              <ul className="divide-y text-sm">
                {order.items.map((item) => (
                  <li key={item.id} className="flex items-center gap-3 py-2">
                    {item.image_url && (
                      <img src={item.image_url} alt="" className="h-10 w-10 rounded object-cover" />
                    )}
                    <span className="flex-1">{item.name}</span>
                    <span className="text-muted-foreground">
                      {item.quantity} × {formatPrice(item.price)}
                    </span>
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  )
}
