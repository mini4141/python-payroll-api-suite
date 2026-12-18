/** The browser talks to one origin: /graphql is proxied to the Strawberry BFF (BFF_URL is read at runtime). */
export const dynamic = 'force-dynamic'

async function proxy(req: Request) {
  const bff = process.env.BFF_URL || 'http://localhost:8040'
  const headers: Record<string, string> = { 'content-type': req.headers.get('content-type') || 'application/json' }
  const auth = req.headers.get('authorization')
  if (auth) headers.authorization = auth
  headers['x-forwarded-for'] = req.headers.get('x-forwarded-for')?.split(',')[0] || 'web'
  const url = new URL(req.url)
  const res = await fetch(`${bff}/graphql${url.search}`, {
    method: req.method,
    headers,
    body: req.method === 'POST' ? await req.text() : undefined,
  })
  return new Response(res.body, { status: res.status, headers: { 'content-type': res.headers.get('content-type') || 'application/json' } })
}

export { proxy as GET, proxy as POST }
