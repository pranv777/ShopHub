import { describe, expect, it } from 'vitest'
import { cn, formatPrice } from './utils'

describe('utils', () => {
  it('merges tailwind classes, last one wins', () => {
    expect(cn('px-2 py-1', 'px-4')).toBe('py-1 px-4')
  })

  it('formats prices in INR', () => {
    expect(formatPrice(1499.5)).toContain('1,499.5')
    expect(formatPrice(1499.5)).toContain('₹')
  })

  it('falls back to zero for invalid values', () => {
    expect(formatPrice(undefined)).toContain('0')
  })
})
