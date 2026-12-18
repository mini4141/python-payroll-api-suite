'use client'

import { useRouter } from 'next/navigation'

/** The A/B call to action. Records the click (GraphQL -> PostgreSQL), then opens the app. */
export function CtaButton({ variant, label }: { variant: 'A' | 'B'; label: string }) {
  const router = useRouter()
  async function click() {
    await fetch('/graphql', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ query: 'mutation($v:String!){ctaClick(variant:$v)}', variables: { v: variant } }),
    }).catch(() => undefined)
    router.push('/app')
  }
  return (
    <button
      type="button"
      onClick={click}
      data-variant={variant}
      className={
        variant === 'A'
          ? 'rounded-md bg-brand-700 px-6 py-3 font-semibold text-white hover:bg-brand-600'
          : 'rounded-full bg-emerald-700 px-7 py-3 font-semibold text-white shadow-lg hover:bg-emerald-800'
      }
    >
      {label}
    </button>
  )
}
