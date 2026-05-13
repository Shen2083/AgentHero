import type { Verdict } from '../types';

interface Props {
  verdict: Verdict;
}

function verdictTone(rating: number, confidence: number): { label: string; colorClass: string; bgClass: string } {
  if (confidence < 0.3) return { label: 'Insufficient evidence', colorClass: 'text-ink/60', bgClass: 'bg-ink/5' };
  if (rating >= 4.2) return { label: 'Trustworthy', colorClass: 'text-trust', bgClass: 'bg-trust/5' };
  if (rating >= 3.2) return { label: 'Mixed', colorClass: 'text-caution', bgClass: 'bg-caution/5' };
  return { label: 'Avoid', colorClass: 'text-avoid', bgClass: 'bg-avoid/5' };
}

export function VerdictCard({ verdict }: Props) {
  const tone = verdictTone(verdict.aggregate_rating, verdict.confidence);

  return (
    <article className="mt-12">
      {/* Verdict banner */}
      <div className={`${tone.bgClass} px-8 py-6 mb-10`}>
        <p className="label mb-2">Verdict</p>
        <p className={`font-display text-4xl font-semibold ${tone.colorClass}`}>{tone.label}</p>
      </div>

      {/* Numbers */}
      <div className="grid grid-cols-3 gap-8 mb-12">
        <div>
          <p className="label mb-2">Rating</p>
          <p className="font-display text-5xl font-semibold">{verdict.aggregate_rating.toFixed(1)}</p>
          <p className="font-mono text-xs text-ink/50 mt-1">out of 5</p>
        </div>
        <div>
          <p className="label mb-2">Confidence</p>
          <p className="font-display text-5xl font-semibold">{Math.round(verdict.confidence * 100)}<span className="text-2xl">%</span></p>
          <p className="font-mono text-xs text-ink/50 mt-1">in the aggregate</p>
        </div>
        <div>
          <p className="label mb-2">Sample</p>
          <p className="font-display text-5xl font-semibold tabular-nums">{verdict.total_reviews.toLocaleString()}</p>
          <p className="font-mono text-xs text-ink/50 mt-1">reviews considered</p>
        </div>
      </div>

      {/* Red flags */}
      {verdict.red_flags.length > 0 && (
        <section className="rule pt-8 mb-12">
          <p className="label mb-4 text-avoid">Red flags</p>
          <ul className="space-y-3">
            {verdict.red_flags.map((f) => (
              <li key={f.code} className="flex items-start gap-4">
                <span className={`font-mono text-xs uppercase tracking-wider px-2 py-1 ${f.severity === 'high' ? 'bg-avoid text-paper' : f.severity === 'medium' ? 'bg-caution text-paper' : 'bg-ink/10'}`}>
                  {f.severity}
                </span>
                <p className="text-ink/80">{f.description}</p>
              </li>
            ))}
          </ul>
        </section>
      )}

      {/* Praises and complaints */}
      <div className="grid md:grid-cols-2 gap-12 rule pt-8 mb-12">
        <section>
          <p className="label mb-4">What people praise</p>
          <ul className="space-y-4">
            {verdict.praises.map((p, i) => (
              <li key={i}>
                <p className="font-display text-xl mb-1">{p.label}</p>
                <p className="text-ink/70 text-sm leading-relaxed">{p.description}</p>
                <p className="font-mono text-xs text-ink/40 mt-1">{p.supporting_review_count} reviews</p>
              </li>
            ))}
          </ul>
        </section>
        <section>
          <p className="label mb-4">What people complain about</p>
          <ul className="space-y-4">
            {verdict.complaints.map((c, i) => (
              <li key={i}>
                <p className="font-display text-xl mb-1">{c.label}</p>
                <p className="text-ink/70 text-sm leading-relaxed">{c.description}</p>
                <p className="font-mono text-xs text-ink/40 mt-1">{c.supporting_review_count} reviews</p>
              </li>
            ))}
          </ul>
        </section>
      </div>

      {/* Per-platform breakdown */}
      <section className="rule pt-8">
        <p className="label mb-4">Sources</p>
        <div className="space-y-3 font-mono text-sm">
          {verdict.platforms.map((p) => (
            <div key={p.platform} className="flex justify-between text-ink/80">
              <span className="capitalize">{p.platform}</span>
              <span className="tabular-nums">
                {p.found
                  ? `${p.rating !== null ? p.rating.toFixed(1) : 'n/a'} · ${p.review_count.toLocaleString()} reviews`
                  : `not found${p.error ? ` (${p.error})` : ''}`}
              </span>
            </div>
          ))}
        </div>
      </section>
    </article>
  );
}
