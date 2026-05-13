// Mirrors backend/app/models/schemas.py
// Keep in sync manually for v1; consider zod or openapi codegen later.

export type PlatformName = 'google' | 'reddit' | 'trustpilot' | 'app_store' | 'play_store' | 'bbb';

export type EventType =
  | 'plan_start'
  | 'plan_complete'
  | 'platform_start'
  | 'platform_complete'
  | 'scoring'
  | 'synthesising'
  | 'verdict'
  | 'error';

export interface Review {
  text: string;
  rating: number | null;
  author: string | null;
  posted_at: string | null;
  source_url: string | null;
  verified: boolean | null;
}

export interface PlatformResult {
  platform: PlatformName;
  found: boolean;
  rating: number | null;
  review_count: number;
  reviews: Review[];
  metadata: Record<string, unknown>;
  error: string | null;
  fetched_at: string;
}

export interface Theme {
  label: string;
  description: string;
  supporting_review_count: number;
}

export interface RedFlag {
  code: string;
  description: string;
  severity: 'low' | 'medium' | 'high';
}

export interface Verdict {
  business_name: string;
  domain: string | null;
  aggregate_rating: number;
  confidence: number;
  total_reviews: number;
  praises: Theme[];
  complaints: Theme[];
  red_flags: RedFlag[];
  platforms: PlatformResult[];
  generated_at: string;
}

export interface StreamEvent {
  type: EventType;
  payload: Record<string, unknown>;
  message: string | null;
}
