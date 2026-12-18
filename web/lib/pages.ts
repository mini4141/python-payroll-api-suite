import config from '@payload-config'
import { unstable_cache } from 'next/cache'
import { getPayload } from 'payload'

import type { Block } from '@/components/Blocks'

export type MarketingPage = { title: string; description: string; layout: Block[] }

/** The published version of a CMS page (Payload local API, no HTTP hop), cached until a publish revalidates `pages`. */
export const getPage = unstable_cache(
  async (slug: string): Promise<MarketingPage | null> => {
    const payload = await getPayload({ config })
    const res = await payload.find({ collection: 'pages', where: { slug: { equals: slug } }, limit: 1, draft: false })
    return (res.docs[0] as unknown as MarketingPage) ?? null
  },
  ['cms-page'],
  { tags: ['pages'] },
)
