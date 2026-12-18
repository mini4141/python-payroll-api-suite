'use client'

import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { useEffect, useState } from 'react'

import { getToken, gql, setToken } from '@/lib/graphql'
import type { Run } from '@/lib/types'

export default function AppHome() {
  const router = useRouter()
  const [authed, setAuthed] = useState<boolean | null>(null)
  const [runs, setRuns] = useState<Run[]>([])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => setAuthed(Boolean(getToken())), [])
  useEffect(() => {
    if (!authed) return
    gql<{ runs: Run[] }>('{ runs { id period status payslips createdAt } }')
      .then((d) => setRuns(d.runs))
      .catch((e) => {
        setError(e.message)
        if (String(e.message).includes('not authenticated')) setAuthed(false)
      })
  }, [authed])

  async function login(form: FormData) {
    setError('')
    try {
      const d = await gql<{ login: { token: string } }>(
        'mutation($u:String!,$p:String!){ login(username:$u,password:$p){ token } }',
        { u: form.get('username'), p: form.get('password') },
      )
      setToken(d.login.token)
      setAuthed(true)
    } catch (e) {
      setError((e as Error).message)
    }
  }

  async function startRun(form: FormData) {
    setBusy(true)
    try {
      const d = await gql<{ startRun: { id: string } }>('mutation($p:String!){ startRun(period:$p){ id } }', {
        p: form.get('period'),
      })
      router.push(`/app/runs/${d.startRun.id}`)
    } catch (e) {
      setError((e as Error).message)
      setBusy(false)
    }
  }

  if (authed === null) return null
  if (!authed)
    return (
      <form action={login} className="mx-auto max-w-sm space-y-3 rounded-lg border border-slate-200 bg-white p-6">
        <h1 className="text-xl font-semibold">Sign in</h1>
        <label className="block text-sm">
          Email
          <input name="username" defaultValue="demo@payroll.local" className="mt-1 w-full rounded border p-2" />
        </label>
        <label className="block text-sm">
          Password
          <input name="password" type="password" className="mt-1 w-full rounded border p-2" />
        </label>
        <button className="w-full rounded bg-brand-700 py-2 font-semibold text-white">Sign in</button>
        {error && <p className="text-sm text-red-700">{error}</p>}
      </form>
    )

  return (
    <div className="space-y-6">
      <form action={startRun} className="flex items-end gap-3 rounded-lg border border-slate-200 bg-white p-4">
        <label className="text-sm">
          Period
          <input name="period" defaultValue="2026-12" pattern="\d{4}-\d{2}" className="mt-1 block rounded border p-2" />
        </label>
        <button disabled={busy} className="rounded bg-brand-700 px-4 py-2 font-semibold text-white disabled:opacity-60">
          {busy ? 'Running…' : 'Run payroll for 50 employees'}
        </button>
      </form>
      {error && <p className="text-sm text-red-700">{error}</p>}
      <h1 className="text-xl font-semibold">Recent runs</h1>
      <ul className="divide-y rounded-lg border border-slate-200 bg-white">
        {runs.map((r) => (
          <li key={r.id} className="flex justify-between px-4 py-2 text-sm">
            <Link href={`/app/runs/${r.id}`} className="font-mono text-brand-700 underline">
              {r.period} · {r.id.slice(0, 8)}
            </Link>
            <span>
              {r.payslips} payslips · {r.status}
            </span>
          </li>
        ))}
        {runs.length === 0 && <li className="px-4 py-2 text-sm text-slate-600">No runs yet.</li>}
      </ul>
    </div>
  )
}
