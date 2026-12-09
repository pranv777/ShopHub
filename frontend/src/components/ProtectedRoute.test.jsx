import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import ProtectedRoute from './ProtectedRoute'

const mockAuth = vi.fn()
vi.mock('@/context/AuthContext', () => ({ useAuth: () => mockAuth() }))

function renderRoute(roles) {
  return render(
    <MemoryRouter initialEntries={['/secret']}>
      <Routes>
        <Route path="/" element={<p>home page</p>} />
        <Route path="/login" element={<p>login page</p>} />
        <Route
          path="/secret"
          element={
            <ProtectedRoute roles={roles}>
              <p>secret page</p>
            </ProtectedRoute>
          }
        />
      </Routes>
    </MemoryRouter>,
  )
}

describe('ProtectedRoute', () => {
  beforeEach(() => mockAuth.mockReset())

  it('redirects anonymous visitors to login', () => {
    mockAuth.mockReturnValue({ user: null, loading: false })
    renderRoute(['admin'])
    expect(screen.getByText('login page')).toBeInTheDocument()
  })

  it('redirects users without the required role', () => {
    mockAuth.mockReturnValue({ user: { role: 'user' }, loading: false })
    renderRoute(['admin', 'sales'])
    expect(screen.getByText('home page')).toBeInTheDocument()
  })

  it('renders children for an allowed role', () => {
    mockAuth.mockReturnValue({ user: { role: 'sales' }, loading: false })
    renderRoute(['admin', 'sales'])
    expect(screen.getByText('secret page')).toBeInTheDocument()
  })
})
