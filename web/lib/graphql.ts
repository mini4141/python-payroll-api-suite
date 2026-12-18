'use client'

const TOKEN_KEY = 'payroll-suite-token'

export const getToken = () => (typeof window === 'undefined' ? null : window.localStorage.getItem(TOKEN_KEY))
export const setToken = (t: string) => window.localStorage.setItem(TOKEN_KEY, t)

/** POST /graphql (proxied to the BFF) with the stored JWT. Throws on GraphQL errors. */
export async function gql<T>(query: string, variables: Record<string, unknown> = {}): Promise<T> {
  const token = getToken()
  const res = await fetch('/graphql', {
    method: 'POST',
    headers: { 'content-type': 'application/json', ...(token ? { authorization: `Bearer ${token}` } : {}) },
    body: JSON.stringify({ query, variables }),
  })
  const body = await res.json()
  if (body.errors?.length) throw new Error(body.errors[0].message)
  return body.data as T
}
