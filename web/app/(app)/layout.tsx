import type { Metadata } from 'next'
import Link from 'next/link'
import React from 'react'

import '../globals.css'

export const metadata: Metadata = { title: 'Payroll Suite app', robots: { index: false } }

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-slate-50 text-ink antialiased">
        <header className="border-b border-slate-200 bg-white">
          <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-3">
            <Link href="/app" className="font-bold">
              Payroll Suite
            </Link>
            <nav className="flex gap-6 text-sm font-medium">
              <Link href="/app">Runs</Link>
              <Link href="/app/search">Search</Link>
            </nav>
          </div>
        </header>
        <main className="mx-auto max-w-6xl px-6 py-8">{children}</main>
      </body>
    </html>
  )
}
