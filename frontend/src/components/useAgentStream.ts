import { useEffect, useRef, useState } from 'react';
import type { EventType, StreamEvent, Verdict } from '../types';

type Status = 'idle' | 'streaming' | 'done' | 'error';

interface AgentStreamArgs {
  businessName: string;
  domain?: string;
  country?: string;
  enabled: boolean;
}

interface AgentStreamResult {
  status: Status;
  events: StreamEvent[];
  verdict: Verdict | null;
  error: string | null;
}

// Subset of EventTypes that we want to log to the stream UI
const STREAMING_EVENTS = new Set<EventType>([
  'plan_start',
  'plan_complete',
  'platform_start',
  'platform_complete',
  'scoring',
  'synthesising',
]);

export function useAgentStream({ businessName, domain, country = 'GB', enabled }: AgentStreamArgs): AgentStreamResult {
  const [status, setStatus] = useState<Status>('idle');
  const [events, setEvents] = useState<StreamEvent[]>([]);
  const [verdict, setVerdict] = useState<Verdict | null>(null);
  const [error, setError] = useState<string | null>(null);
  const sourceRef = useRef<EventSource | null>(null);

  useEffect(() => {
    if (!enabled || !businessName) return;

    setStatus('streaming');
    setEvents([]);
    setVerdict(null);
    setError(null);

    const params = new URLSearchParams({ business_name: businessName, country });
    if (domain) params.set('domain', domain);

    const source = new EventSource(`/search?${params.toString()}`);
    sourceRef.current = source;

    const handle = (type: EventType) => (e: MessageEvent) => {
      try {
        const data = JSON.parse(e.data) as { payload: Record<string, unknown>; message: string | null };
        const event: StreamEvent = { type, payload: data.payload ?? {}, message: data.message ?? null };

        if (STREAMING_EVENTS.has(type)) {
          setEvents((prev) => [...prev, event]);
        }
        if (type === 'verdict') {
          setVerdict(data.payload as unknown as Verdict);
          setStatus('done');
          source.close();
        }
        if (type === 'error') {
          setError(data.message ?? 'Unknown error');
          setStatus('error');
          source.close();
        }
      } catch (err) {
        console.error('parse error', err);
      }
    };

    const allEvents: EventType[] = [
      'plan_start',
      'plan_complete',
      'platform_start',
      'platform_complete',
      'scoring',
      'synthesising',
      'verdict',
      'error',
    ];
    allEvents.forEach((t) => source.addEventListener(t, handle(t) as EventListener));

    source.onerror = () => {
      // EventSource auto-reconnects; we only treat it as fatal if we never got a verdict
      if (status === 'streaming') {
        setError('Connection lost.');
        setStatus('error');
        source.close();
      }
    };

    return () => {
      source.close();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [businessName, domain, country, enabled]);

  return { status, events, verdict, error };
}
