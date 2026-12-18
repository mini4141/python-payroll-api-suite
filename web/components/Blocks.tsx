import { CtaButton } from './CtaButton'

export type Block =
  | { blockType: 'hero'; heading: string; subheading: string }
  | { blockType: 'features'; items: { title: string; text: string }[] }
  | { blockType: 'pricing'; heading: string; plans: { name: string; price: string; period: string; features: string }[] }
  | { blockType: 'cta'; headingA: string; headingB: string; label: string }

/** Renders the Payload CMS blocks of a marketing page. */
export function Blocks({ blocks, variant }: { blocks: Block[]; variant: 'A' | 'B' }) {
  return (
    <>
      {blocks.map((b, i) => {
        switch (b.blockType) {
          case 'hero':
            return (
              <section key={i} className="bg-brand-50 px-6 py-20 text-center">
                <h1 className="mx-auto max-w-3xl text-4xl font-bold tracking-tight text-ink md:text-5xl">{b.heading}</h1>
                <p className="mx-auto mt-4 max-w-2xl text-lg text-slate-700">{b.subheading}</p>
              </section>
            )
          case 'features':
            return (
              <section key={i} className="mx-auto grid max-w-5xl gap-6 px-6 py-16 md:grid-cols-3">
                {b.items.map((f) => (
                  <div key={f.title}>
                    <h2 className="text-lg font-semibold text-ink">{f.title}</h2>
                    <p className="mt-2 text-slate-700">{f.text}</p>
                  </div>
                ))}
              </section>
            )
          case 'pricing':
            return (
              <section key={i} className="mx-auto max-w-5xl px-6 py-16">
                <h2 className="text-center text-3xl font-bold text-ink">{b.heading}</h2>
                <div className="mt-10 grid gap-6 md:grid-cols-3">
                  {b.plans.map((p) => (
                    <div key={p.name} className="rounded-xl border border-slate-200 p-6" data-testid="plan">
                      <h3 className="text-lg font-semibold">{p.name}</h3>
                      <p className="mt-3">
                        <span className="text-3xl font-bold text-ink" data-testid="plan-price">
                          {p.price}
                        </span>
                        <span className="text-slate-700"> {p.period}</span>
                      </p>
                      <ul className="mt-4 list-disc pl-5 text-slate-700">
                        {p.features.split('\n').map((f) => (
                          <li key={f}>{f}</li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              </section>
            )
          case 'cta':
            return (
              <section key={i} className="bg-ink px-6 py-16 text-center">
                <h2 className="text-2xl font-semibold text-white" data-testid="cta-heading">
                  {variant === 'A' ? b.headingA : b.headingB}
                </h2>
                <div className="mt-6">
                  <CtaButton variant={variant} label={b.label} />
                </div>
              </section>
            )
        }
      })}
    </>
  )
}
