import type { Payload } from 'payload'

/** First start: an admin user and the home and pricing pages, so the site never starts empty. */
export async function seedCms(payload: Payload) {
  const email = process.env.CMS_ADMIN_EMAIL || 'admin@payroll.local'
  const password = process.env.CMS_ADMIN_PASSWORD
  if (password) {
    const users = await payload.find({ collection: 'users', where: { email: { equals: email } }, limit: 1 })
    if (users.totalDocs === 0) await payload.create({ collection: 'users', data: { email, password } })
  }
  const existing = await payload.find({ collection: 'pages', limit: 10, depth: 0 })
  if (existing.totalDocs > 0) return
  const cta = {
    blockType: 'cta' as const,
    headingA: 'Run your first multi-country payroll today',
    headingB: 'See 50 payslips and invoices in under a minute',
    label: 'Start a payroll run',
  }
  await payload.create({
    collection: 'pages',
    data: {
      title: 'Home',
      slug: 'home',
      _status: 'published',
      description: 'Payroll and invoicing for teams in many countries: payslips, invoices and search in one place.',
      layout: [
        {
          blockType: 'hero',
          heading: 'Global payroll that agrees on every cent',
          subheading:
            'Run payroll for every country you hire in, issue categorised invoices per cost centre and find any line in seconds.',
        },
        {
          blockType: 'features',
          items: [
            { title: 'One run, every country', text: 'Payslips in minor units with one flat rate per country.' },
            { title: 'Invoices that explain themselves', text: 'A local model tags each invoice line.' },
            { title: 'Search everything', text: 'Full-text and category search across every invoice.' },
          ],
        },
        cta,
      ],
    },
  })
  await payload.create({
    collection: 'pages',
    data: {
      title: 'Pricing',
      slug: 'pricing',
      _status: 'published',
      description: 'Simple per-employee pricing for multi-country payroll and invoicing.',
      layout: [
        {
          blockType: 'pricing',
          heading: 'Simple pricing per employee',
          plans: [
            { name: 'Starter', price: '€29', period: 'per employee / month', features: 'Up to 25 employees\nPayslip PDFs\nEmail support' },
            { name: 'Growth', price: '€49', period: 'per employee / month', features: 'Unlimited employees\nInvoice categorisation\nSearch' },
            { name: 'Enterprise', price: 'Custom', period: 'annual contract', features: 'Dedicated support\nSSO\nCustom cost centres' },
          ],
        },
        cta,
      ],
    },
  })
  payload.logger.info('cms seeded: admin user, home and pricing pages')
}
