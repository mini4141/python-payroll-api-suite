const COLOURS: Record<string, string> = {
  salaries: 'bg-blue-100 text-blue-900',
  taxes: 'bg-amber-100 text-amber-900',
  benefits: 'bg-emerald-100 text-emerald-900',
  fees: 'bg-violet-100 text-violet-900',
  other: 'bg-slate-200 text-slate-900',
}

/** An invoice line category and where it came from (`llm` or keyword `fallback`). */
export function CategoryBadge({ category, source }: { category: string; source: string }) {
  return (
    <span className="inline-flex items-center gap-1 text-xs font-medium">
      <span className={`rounded px-2 py-0.5 ${COLOURS[category] ?? COLOURS.other}`}>{category}</span>
      <span
        className={`rounded border px-1.5 py-0.5 ${source === 'llm' ? 'border-blue-300 text-blue-800' : 'border-slate-300 text-slate-700'}`}
        title={source === 'llm' ? 'categorised by the local LLM' : 'LLM timed out: keyword fallback'}
      >
        {source}
      </span>
    </span>
  )
}
