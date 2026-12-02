/** The notes under a payroll calculator: the structure at a glance, the sections, the worked examples, the checklist and the "Note" box. Plain content, no state. */
import type { Guide } from '@/lib/calculators/guides';

export function CalculatorGuide({ guide }: { guide: Guide }) {
  return (
    <section aria-labelledby={`${guide.id}-title`} className="space-y-6 rounded-xl border border-line bg-white p-6 shadow-sm">
      <header>
        <h2 id={`${guide.id}-title`} className="text-xl font-bold text-ink">{guide.title}</h2>
        <p className="mt-1 text-sm leading-relaxed text-ink-muted">{guide.intro}</p>
      </header>

      <dl className="grid gap-px overflow-hidden rounded-lg border border-line bg-line sm:grid-cols-2">
        {guide.atAGlance.map(([label, value]) => (
          <div key={label} className="bg-surface-muted px-4 py-3">
            <dt className="text-[11px] font-semibold uppercase tracking-wide text-ink-muted">{label}</dt>
            <dd className="mt-0.5 text-sm font-semibold text-ink">{value}</dd>
          </div>
        ))}
      </dl>

      <div className="grid gap-6 lg:grid-cols-2">
        {guide.sections.map((section) => (
          <div key={section.heading}>
            <h3 className="text-sm font-bold text-ink">{section.heading}</h3>
            <ul className="mt-2 space-y-2 text-sm leading-relaxed text-ink-soft">
              {section.points.map((point) => (
                <li key={point} className="flex gap-2"><span aria-hidden="true" className="mt-2 h-1.5 w-1.5 flex-none rounded-full bg-brand-500" /><span>{point}</span></li>
              ))}
            </ul>
          </div>
        ))}
      </div>

      <div>
        <h3 className="text-sm font-bold text-ink">Worked examples</h3>
        <div className="mt-3 grid gap-4 lg:grid-cols-2">
          {guide.examples.map((example) => (
            <div key={example.title} className="rounded-lg border border-line p-4">
              <p className="text-sm font-semibold text-ink">{example.title}</p>
              <ul className="mt-2 space-y-1 text-sm leading-relaxed text-ink-soft">
                {example.lines.map((line) => <li key={line}>{line}</li>)}
              </ul>
            </div>
          ))}
        </div>
      </div>

      <div>
        <h3 className="text-sm font-bold text-ink">{guide.checklistTitle}</h3>
        <ol className="mt-2 grid gap-x-6 gap-y-1.5 text-sm leading-relaxed text-ink-soft sm:grid-cols-2">
          {guide.checklist.map((item, index) => (
            <li key={item} className="flex gap-2"><span className="w-5 flex-none text-right font-semibold text-brand-600">{index + 1}.</span><span>{item}</span></li>
          ))}
        </ol>
      </div>

      <div className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm leading-relaxed text-amber-900">
        <p><strong className="font-semibold">Note:</strong> {guide.note}</p>
        <p className="mt-2 text-xs">
          Reading:{' '}
          {guide.sources.map((source, index) => (
            <span key={source.url}>
              {index > 0 ? ' · ' : ''}
              <a href={source.url} target="_blank" rel="noopener noreferrer" className="font-medium underline underline-offset-2 hover:text-amber-950">{source.label}</a>
            </span>
          ))}
        </p>
      </div>
    </section>
  );
}
