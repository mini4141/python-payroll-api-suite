import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { CategoryBadge } from './CategoryBadge'

describe('CategoryBadge', () => {
  it('shows the category and marks a keyword fallback', () => {
    render(<CategoryBadge category="benefits" source="fallback" />)
    expect(screen.getByText('benefits')).toBeTruthy()
    expect(screen.getByText('fallback').getAttribute('title')).toContain('keyword fallback')
  })
})
