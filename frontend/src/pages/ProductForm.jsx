import axios from 'axios'
import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { useToast } from '@/context/ToastContext'
import api, { getErrorMessage } from '@/lib/api'

const EMPTY = { name: '', description: '', price: '', category: '', image_url: '' }

/**
 * Direct-to-Cloudinary upload: the backend only signs the request, the browser sends the file
 * to Cloudinary, and we store just the returned secure URL.
 */
async function uploadToCloudinary(file) {
  const { data: sig } = await api.get('/products/upload-signature')
  const body = new FormData()
  body.append('file', file)
  body.append('api_key', sig.api_key)
  body.append('timestamp', sig.timestamp)
  body.append('folder', sig.folder)
  body.append('signature', sig.signature)
  // Plain axios (not our api instance) so the app's JWT is never sent to Cloudinary
  const { data } = await axios.post(sig.upload_url, body)
  return data.secure_url
}

export default function ProductForm() {
  const { id } = useParams()
  const isEdit = Boolean(id)
  const navigate = useNavigate()
  const { success, error } = useToast()
  const [form, setForm] = useState(EMPTY)
  const [uploading, setUploading] = useState(false)
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    if (!isEdit) return
    api
      .get(`/products/${id}`)
      .then((res) => {
        const p = res.data
        setForm({
          name: p.name,
          description: p.description,
          price: String(p.price),
          category: p.category,
          image_url: p.image_url || '',
        })
      })
      .catch((e) => error(getErrorMessage(e, 'Could not load product')))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id, isEdit])

  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target.value }))

  const onFile = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    setUploading(true)
    try {
      const url = await uploadToCloudinary(file)
      setForm((f) => ({ ...f, image_url: url }))
      success('Image uploaded')
    } catch (err) {
      error(getErrorMessage(err, 'Image upload failed'))
    } finally {
      setUploading(false)
    }
  }

  const onSubmit = async (e) => {
    e.preventDefault()
    setSaving(true)
    const payload = {
      name: form.name,
      description: form.description,
      price: form.price,
      category: form.category,
      image_url: form.image_url || null,
    }
    try {
      if (isEdit) await api.put(`/products/${id}`, payload)
      else await api.post('/products', payload)
      success(isEdit ? 'Product updated' : 'Product created')
      navigate('/manage/products')
    } catch (err) {
      error(getErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  return (
    <Card className="mx-auto max-w-2xl">
      <CardHeader>
        <CardTitle>{isEdit ? 'Edit product' : 'Add product'}</CardTitle>
      </CardHeader>
      <CardContent>
        <form onSubmit={onSubmit} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="name">Name</Label>
            <Input id="name" required value={form.name} onChange={set('name')} />
          </div>
          <div className="space-y-2">
            <Label htmlFor="description">Description</Label>
            <Textarea id="description" value={form.description} onChange={set('description')} />
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="price">Price (₹)</Label>
              <Input
                id="price"
                type="number"
                step="0.01"
                min="0.01"
                required
                value={form.price}
                onChange={set('price')}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="category">Category</Label>
              <Input id="category" required value={form.category} onChange={set('category')} />
            </div>
          </div>
          <div className="space-y-2">
            <Label htmlFor="image">Image</Label>
            <Input id="image" type="file" accept="image/*" onChange={onFile} disabled={uploading} />
            {uploading && <p className="text-sm text-muted-foreground">Uploading to Cloudinary…</p>}
            {form.image_url && (
              <img
                src={form.image_url}
                alt="Preview"
                className="mt-2 h-40 rounded-md border object-cover"
              />
            )}
          </div>
          <div className="flex gap-2">
            <Button type="submit" disabled={saving || uploading}>
              {saving ? 'Saving…' : 'Save product'}
            </Button>
            <Button variant="outline" onClick={() => navigate('/manage/products')}>
              Cancel
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  )
}
