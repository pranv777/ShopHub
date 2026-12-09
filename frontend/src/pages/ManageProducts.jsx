import { Pencil, Plus, Trash2 } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { useAuth } from '@/context/AuthContext'
import { useToast } from '@/context/ToastContext'
import api, { getErrorMessage } from '@/lib/api'
import { formatPrice } from '@/lib/utils'

export default function ManageProducts() {
  const { user } = useAuth()
  const { success, error } = useToast()
  const navigate = useNavigate()
  const [products, setProducts] = useState([])
  const [loading, setLoading] = useState(true)

  const load = useCallback(() => {
    api
      .get('/products/manage')
      .then((res) => setProducts(res.data))
      .catch((e) => error(getErrorMessage(e)))
      .finally(() => setLoading(false))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(load, [load])

  const remove = async (product) => {
    if (!window.confirm(`Delete "${product.name}"?`)) return
    try {
      await api.delete(`/products/${product.id}`)
      success('Product deleted')
      load()
    } catch (e) {
      error(getErrorMessage(e))
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">
          {user.role === 'admin' ? 'All products' : 'My products'}
        </h1>
        <Button onClick={() => navigate('/manage/products/new')}>
          <Plus className="h-4 w-4" /> Add product
        </Button>
      </div>

      {loading ? (
        <p className="text-muted-foreground">Loading…</p>
      ) : products.length === 0 ? (
        <p className="text-muted-foreground">
          No products yet.{' '}
          <Link to="/manage/products/new" className="text-primary underline">
            Add your first one
          </Link>
        </p>
      ) : (
        <Card>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Image</TableHead>
                <TableHead>Name</TableHead>
                <TableHead>Category</TableHead>
                <TableHead>Price</TableHead>
                {user.role === 'admin' && <TableHead>Seller ID</TableHead>}
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {products.map((p) => (
                <TableRow key={p.id}>
                  <TableCell>
                    {p.image_url && (
                      <img src={p.image_url} alt="" className="h-12 w-12 rounded object-cover" />
                    )}
                  </TableCell>
                  <TableCell className="font-medium">{p.name}</TableCell>
                  <TableCell>{p.category}</TableCell>
                  <TableCell>{formatPrice(p.price)}</TableCell>
                  {user.role === 'admin' && <TableCell>{p.seller_id}</TableCell>}
                  <TableCell className="space-x-1 text-right">
                    <Button
                      variant="outline"
                      size="icon"
                      aria-label={`Edit ${p.name}`}
                      onClick={() => navigate(`/manage/products/${p.id}/edit`)}
                    >
                      <Pencil className="h-4 w-4" />
                    </Button>
                    <Button
                      variant="outline"
                      size="icon"
                      aria-label={`Delete ${p.name}`}
                      onClick={() => remove(p)}
                    >
                      <Trash2 className="h-4 w-4 text-destructive" />
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </Card>
      )}
    </div>
  )
}
