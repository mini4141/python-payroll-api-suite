import type { Metadata } from 'next'
import Link from 'next/link'
import React from 'react'

import '../globals.css'

export const metadata: Metadata = {
  title: { default: 'Payroll Suite', template: '%s | Payroll Suite' },
  metadataBase: new URL(process.env.SITE_URL || 'http://localhost:3410'),
}

export default function MarketingLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="bg-white text-ink antialiased">
        <header className="mx-auto flex max-w-5xl items-center justify-between px-6 py-4">
          <Link href="/" className="text-lg font-bold">
            Payroll Suite
          </Link>
          <nav className="flex gap-6 text-sm font-medium">
            <Link href="/pricing">Pricing</Link>
            <Link href="/app">Sign in</Link>
          </nav>
        </header>
        <main>{children}</main>
        <footer className="px-6 py-8 text-center text-sm text-slate-600">Demo product. No real payroll rules.</footer>
      </body>
    </html>
  )
}
