import { NextResponse, type NextRequest } from 'next/server'

const COOKIE = 'cta_variant'

/** A/B test: assign variant A or B once (cookie), then serve the static page for that variant. */
export function middleware(req: NextRequest) {
  let variant = req.cookies.get(COOKIE)?.value
  const assign = variant !== 'A' && variant !== 'B'
  if (assign) variant = Math.random() < 0.5 ? 'A' : 'B'
  const url = req.nextUrl.clone()
  url.pathname = `/${variant!.toLowerCase()}${req.nextUrl.pathname === '/' ? '' : req.nextUrl.pathname}`
  const res = NextResponse.rewrite(url)
  if (assign) res.cookies.set(COOKIE, variant!, { path: '/', maxAge: 60 * 60 * 24 * 30, sameSite: 'lax' })
  return res
}

export const config = { matcher: ['/', '/pricing'] }
