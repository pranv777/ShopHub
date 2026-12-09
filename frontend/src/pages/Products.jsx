import { Search } from 'lucide-react'
import { useEffect, useState } from 'react'
import ProductCard from '@/components/ProductCard'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Select } from '@/components/ui/select'
import api, { getErrorMessage } from '@/lib/api'

const PAGE_SIZE = 12

export default function Products() {
  const [filters, setFilters] = useState({
    q: '',
    category: '',
    min_price: '',
    max_price: '',
    sort: 'newest',
  })
  const [debouncedFilters, setDebouncedFilters] = useState(filters)
  const [page, setPage] = useState(1)
  const [categories, setCategories] = useState([])
  const [data, setData] = useState({ items: [], total: 0 })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    api
      .get('/products/categories')
      .then((res) => setCategories(res.data))
      .catch(() => setCategories([]))
  }, [])

  // Debounce typing so we don't hit the API on every keystroke
  useEffect(() => {
    const t = setTimeout(() => {
      setDebouncedFilters(filters)
      setPage(1)
    }, 300)
    return () => clearTimeout(t)
  }, [filters])

  useEffect(() => {
    const params = { page, page_size: PAGE_SIZE, sort: debouncedFilters.sort }
    for (const key of ['q', 'category', 'min_price', 'max_price']) {
      if (debouncedFilters[key] !== '') params[key] = debouncedFilters[key]
    }
    setLoading(true)
    api
      .get('/products', { params })
      .then((res) => {
        setData(res.data)
        setError('')
      })
      .catch((e) => setError(getErrorMessage(e, 'Could not load products')))
      .finally(() => setLoading(false))
  }, [debouncedFilters, page])

  const update = (key) => (e) => setFilters((f) => ({ ...f, [key]: e.target.value }))
  const totalPages = Math.max(1, Math.ceil(data.total / PAGE_SIZE))

  return (
    <div className="space-y-6">
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
        <div className="relative sm:col-span-2">
          <Search className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
          <Input
            className="pl-9"
            placeholder="Search products…"
            value={filters.q}
            onChange={update('q')}
            aria-label="Search products"
          />
        </div>
        <Select value={filters.category} onChange={update('category')} aria-label="Category">
          <option value="">All categories</option>
          {categories.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </Select>
        <Input
          type="number"
          min="0"
          placeholder="Min ₹"
          value={filters.min_price}
          onChange={update('min_price')}
          aria-label="Minimum price"
        />
        <Input
          type="number"
          min="0"
          placeholder="Max ₹"
          value={filters.max_price}
          onChange={update('max_price')}
          aria-label="Maximum price"
        />
        <Select value={filters.sort} onChange={update('sort')} aria-label="Sort by">
          <option value="newest">Newest</option>
          <option value="price_asc">Price: low to high</option>
          <option value="price_desc">Price: high to low</option>
        </Select>
      </div>

      {error && <p className="text-destructive">{error}</p>}
      {loading && <p className="text-muted-foreground">Loading…</p>}
      {!loading && !error && data.items.length === 0 && (
        <p className="py-10 text-center text-muted-foreground">No products match your filters.</p>
      )}

      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {data.items.map((p) => (
          <ProductCard key={p.id} product={p} />
        ))}
      </div>

      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-4">
          <Button variant="outline" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
            Previous
          </Button>
          <span className="text-sm">
            Page {page} of {totalPages}
          </span>
          <Button
            variant="outline"
            disabled={page >= totalPages}
            onClick={() => setPage((p) => p + 1)}
          >
            Next
          </Button>
        </div>
      )}
    </div>
  )
}
