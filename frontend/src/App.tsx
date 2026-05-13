import { useState } from 'react';
import { AgentStream } from './components/AgentStream';
import { VerdictCard } from './components/VerdictCard';
import { useAgentStream } from './components/useAgentStream';

export function App() {
  const [businessName, setBusinessName] = useState('');
  const [domain, setDomain] = useState('');
  const [submitted, setSubmitted] = useState<{ name: string; domain: string } | null>(null);

  const { status, events, verdict, error } = useAgentStream({
    businessName: submitted?.name ?? '',
    domain: submitted?.domain || undefined,
    enabled: submitted !== null,
  });

  const handleSubmit = () => {
    if (!businessName.trim()) return;
    setSubmitted({ name: businessName.trim(), domain: domain.trim() });
  };

  return (
    <main className="max-w-3xl mx-auto px-6 md:px-10 py-16 md:py-24">
      {/* Masthead */}
      <header className="mb-16">
        <p className="label mb-3">AgentHero · Verdict, vol. 1</p>
        <h1 className="font-display text-5xl md:text-6xl font-semibold leading-tight tracking-tight">
          A verdict on any business,<br />in seconds.
        </h1>
        <p className="mt-6 text-ink/70 max-w-xl">
          An agent searches Google, Reddit and other sources in parallel and gives you a
          single answer instead of seven tabs.
        </p>
      </header>

      {/* Search */}
      <section className="rule pt-8 pb-4">
        <div className="grid md:grid-cols-[2fr_1fr_auto] gap-4 items-end">
          <div>
            <label htmlFor="bn" className="label block mb-2">Business name</label>
            <input
              id="bn"
              type="text"
              value={businessName}
              onChange={(e) => setBusinessName(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSubmit()}
              placeholder="e.g. Monzo Bank"
              className="w-full bg-transparent border-b border-ink/40 focus:border-ink outline-none py-2 font-display text-xl placeholder:text-ink/30"
              autoFocus
            />
          </div>
          <div>
            <label htmlFor="dn" className="label block mb-2">Domain (optional)</label>
            <input
              id="dn"
              type="text"
              value={domain}
              onChange={(e) => setDomain(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSubmit()}
              placeholder="e.g. monzo.com"
              className="w-full bg-transparent border-b border-ink/40 focus:border-ink outline-none py-2 font-mono text-sm placeholder:text-ink/30"
            />
          </div>
          <button
            onClick={handleSubmit}
            disabled={!businessName.trim() || status === 'streaming'}
            className="bg-ink text-paper px-6 py-3 font-mono text-xs uppercase tracking-[0.18em] disabled:opacity-30 hover:bg-trust transition-colors"
          >
            {status === 'streaming' ? 'Checking...' : 'Get verdict'}
          </button>
        </div>
      </section>

      {/* Live agent log */}
      <AgentStream events={events} status={status} />

      {/* Error */}
      {error && (
        <div className="mt-12 px-6 py-4 bg-avoid/5 text-avoid font-mono text-sm">
          {error}
        </div>
      )}

      {/* Verdict */}
      {verdict && <VerdictCard verdict={verdict} />}

      {/* Footer */}
      <footer className="mt-32 rule pt-6 flex justify-between font-mono text-xs text-ink/50">
        <span>AgentHero v0.1</span>
        <a href="/methodology" className="hover:text-ink">/methodology</a>
      </footer>
    </main>
  );
}
