import { pageMetadata, renderPage, type VariantParams } from './render'

export const revalidate = 3600
// Rendered on first request and cached (no database at build time); publishing revalidates.
export const dynamicParams = true
export const generateStaticParams = () => []
export const generateMetadata = () => pageMetadata('home')

export default function Home(props: VariantParams) {
  return renderPage('home', props)
}
