import { pageMetadata, renderPage, type VariantParams } from '../render'

export const revalidate = 3600
// Rendered on first request and cached (no database at build time); publishing revalidates.
export const dynamicParams = true
export const generateStaticParams = () => []
export const generateMetadata = () => pageMetadata('pricing')

export default function Pricing(props: VariantParams) {
  return renderPage('pricing', props)
}
