import type { Metadata } from 'next'
import { notFound } from 'next/navigation'

import { Blocks } from '@/components/Blocks'
import { getPage } from '@/lib/pages'

export type VariantParams = { params: Promise<{ variant: string }> }



export async function pageMetadata(slug: string): Promise<Metadata> {
  const page = await getPage(slug)
  return page
    ? { title: page.title, description: page.description, alternates: { canonical: slug === 'home' ? '/' : `/${slug}` } }
    : {}
}

/** A CMS page for CTA variant a or b. The middleware rewrites / and /pricing here, so the HTML stays static. */
export async function renderPage(slug: string, { params }: VariantParams) {
  const { variant } = await params
  if (variant !== 'a' && variant !== 'b') notFound()
  const page = await getPage(slug)
  if (!page) notFound()
  return <Blocks blocks={page.layout} variant={variant === 'a' ? 'A' : 'B'} />
}
