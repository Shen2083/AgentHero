import type { StreamEvent } from '../types';

interface Props {
  events: StreamEvent[];
  status: 'idle' | 'streaming' | 'done' | 'error';
}

export function AgentStream({ events, status }: Props) {
  if (events.length === 0 && status !== 'streaming') return null;

  return (
    <div className="mt-12">
      <p className="label mb-4">Live agent log</p>
      <ol className="space-y-2 font-mono text-sm">
        {events.map((e, i) => (
          <li key={i} className="flex items-start gap-3 text-ink/80">
            <span className="text-ink/40 tabular-nums">{String(i + 1).padStart(2, '0')}</span>
            <span>{e.message ?? e.type}</span>
          </li>
        ))}
        {status === 'streaming' && (
          <li className="flex items-start gap-3 text-ink/60 animate-pulse">
            <span className="text-ink/30 tabular-nums">{String(events.length + 1).padStart(2, '0')}</span>
            <span>thinking...</span>
          </li>
        )}
      </ol>
    </div>
  );
}
