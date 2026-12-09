import { useEffect, useState } from 'react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Select } from '@/components/ui/select'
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

export default function AdminUsers() {
  const { user: me } = useAuth()
  const { success, error } = useToast()
  const [users, setUsers] = useState([])

  useEffect(() => {
    api
      .get('/users')
      .then((res) => setUsers(res.data))
      .catch((e) => error(getErrorMessage(e)))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const patch = async (id, changes) => {
    try {
      const { data } = await api.patch(`/users/${id}`, changes)
      setUsers((list) => list.map((u) => (u.id === id ? data : u)))
      success('User updated')
    } catch (e) {
      error(getErrorMessage(e))
    }
  }

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Manage users</h1>
      <Card>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Name</TableHead>
              <TableHead>Email</TableHead>
              <TableHead>Role</TableHead>
              <TableHead>Status</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {users.map((u) => (
              <TableRow key={u.id}>
                <TableCell className="font-medium">{u.name}</TableCell>
                <TableCell>{u.email}</TableCell>
                <TableCell className="w-44">
                  <Select
                    value={u.role}
                    disabled={u.id === me.id}
                    aria-label={`Role for ${u.email}`}
                    onChange={(e) => patch(u.id, { role: e.target.value })}
                  >
                    <option value="user">User</option>
                    <option value="sales">Sales Person</option>
                    <option value="admin">Admin</option>
                  </Select>
                </TableCell>
                <TableCell>
                  <Badge variant={u.is_active ? 'success' : 'destructive'}>
                    {u.is_active ? 'Active' : 'Disabled'}
                  </Badge>
                </TableCell>
                <TableCell className="text-right">
                  <Button
                    variant="outline"
                    size="sm"
                    disabled={u.id === me.id}
                    onClick={() => patch(u.id, { is_active: !u.is_active })}
                  >
                    {u.is_active ? 'Disable' : 'Enable'}
                  </Button>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Card>
    </div>
  )
}
