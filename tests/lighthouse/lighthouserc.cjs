// Lighthouse CI budgets for the marketing site: SEO, performance and accessibility at least 0.9.
const base = process.env.BASE_URL || 'http://localhost:3410'

module.exports = {
  ci: {
    collect: {
      url: [`${base}/`, `${base}/pricing`],
      numberOfRuns: 3,
      chromePath: process.env.CHROME_PATH,
      settings: {
        preset: 'desktop',
        onlyCategories: ['performance', 'accessibility', 'seo', 'best-practices'],
        chromeFlags: '--headless=new --no-sandbox',
      },
    },
    assert: {
      assertions: {
        'categories:performance': ['error', { minScore: 0.9 }],
        'categories:accessibility': ['error', { minScore: 0.9 }],
        'categories:seo': ['error', { minScore: 0.9 }],
      },
    },
    upload: { target: 'filesystem', outputDir: process.env.LHCI_OUT || '.lighthouseci/reports' },
  },
}
