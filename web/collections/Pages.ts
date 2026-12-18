import { revalidatePath, revalidateTag } from 'next/cache'
import type { Block, CollectionConfig } from 'payload'

const hero: Block = {
  slug: 'hero',
  fields: [
    { name: 'heading', type: 'text', required: true },
    { name: 'subheading', type: 'textarea', required: true },
  ],
}

const features: Block = {
  slug: 'features',
  fields: [
    {
      name: 'items',
      type: 'array',
      fields: [
        { name: 'title', type: 'text', required: true },
        { name: 'text', type: 'textarea', required: true },
      ],
    },
  ],
}

const pricing: Block = {
  slug: 'pricing',
  fields: [
    { name: 'heading', type: 'text', required: true },
    {
      name: 'plans',
      type: 'array',
      fields: [
        { name: 'name', type: 'text', required: true },
        { name: 'price', type: 'text', required: true },
        { name: 'period', type: 'text', required: true },
        { name: 'features', type: 'textarea', required: true, admin: { description: 'One feature per line' } },
      ],
    },
  ],
}

const cta: Block = {
  slug: 'cta',
  fields: [
    { name: 'headingA', type: 'text', required: true, label: 'Heading (variant A)' },
    { name: 'headingB', type: 'text', required: true, label: 'Heading (variant B)' },
    { name: 'label', type: 'text', required: true },
  ],
}

/** Marketing pages built from blocks. Drafts and versions: publishing revalidates the live page. */
export const Pages: CollectionConfig = {
  slug: 'pages',
  admin: { useAsTitle: 'title', defaultColumns: ['title', 'slug', '_status', 'updatedAt'] },
  access: { read: () => true },
  versions: { drafts: true },
  fields: [
    { name: 'title', type: 'text', required: true },
    { name: 'slug', type: 'text', required: true, unique: true, index: true },
    { name: 'description', type: 'textarea', required: true, admin: { description: 'Meta description (SEO)' } },
    { name: 'layout', type: 'blocks', blocks: [hero, features, pricing, cta], required: true },
  ],
  hooks: {
    afterChange: [
      ({ doc, req }) => {
        if (doc._status !== 'published') return doc
        try {
          // the page data is cached under the `pages` tag; the route pattern covers both CTA variants
          revalidateTag('pages')
          revalidatePath(doc.slug === 'home' ? '/[variant]' : `/[variant]/${doc.slug}`, 'page')
        } catch (err) {
          // outside a Next.js request (seed on init) nothing is cached yet
          req.payload.logger.warn({ msg: 'revalidation skipped', slug: doc.slug, err: String(err) })
        }
        req.payload.logger.info({ msg: 'page published, revalidated', slug: doc.slug })
        return doc
      },
    ],
  },
}
