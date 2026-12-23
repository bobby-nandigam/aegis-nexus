// Shapes of the real exported validation report (frontend/public/data/validation_report.json),
// written by `aegis_validation.cli`. All values are actual engine outputs.

export interface CI {
  mean: number | null;
  ci_low: number | null;
  ci_high: number | null;
  n: number;
}

export interface Evidence { name: string; value: number; citation: string; }

export interface E2E {
  seed: number;
  scenario: string;
  engine2_representation: {
    total_merchants: number; anomalous_merchants: number; breadth: number; note: string;
  };
  engine3_cross_merchant: {
    largest_community: number; signature_agreement: number;
    ground_truth_shared_merchants: number; detected_coherent_merchants: number;
    jaccard_vs_truth: number; verdict: string; note: string;
  };
  engine4_investigation: {
    ground_truth: string; hypothesis: string; correct: boolean; confidence: number;
    abstained: boolean; reasoning: string[]; contradictions: string[]; evidence: Evidence[];
  };
  engine5_forecast: {
    example?: string; actual_fail_rate?: number; ar_lite_pred_fail_rate?: number;
    gru_pred_fail_rate?: number; gru_80pct_interval?: [number, number];
    test_pairs?: number; note?: string;
  };
  engine6_decision: {
    incident_kind?: string; estimated_uplift?: Record<string, number>;
    true_uplift?: Record<string, number>; recommended?: string;
    executed_after_policy?: string; policy_note?: string; oracle_best?: string;
    recommended_matches_oracle?: boolean; note?: string;
  };
  engine7_memory: {
    query_true_kind?: string; store_usable_episodes?: number;
    retrieved_neighbours?: { kind: string; distance: number }[];
    memory_vote?: string | null; vote_confidence?: number; vote_matches_truth?: boolean; note?: string;
  };
}

export interface Perf {
  simulator: { events: number; seconds: number; events_per_s: number };
  investigation: { cases: number; seconds: number; ms_per_case: number };
  world_model: { train_pairs: number; fit_seconds: number; inference_ms_for_testset: number };
  memory: { store_size: number; queries: number; us_per_query: number };
}

export interface BenchRow {
  engine: string; ablation: string; comparison: string; metric: string;
  lower_better: boolean; delta: CI; verdict: string;
}

export interface Benchmark {
  quick: boolean;
  rows: BenchRow[];
  summary: { ablations: number; ci_clear_wins: number };
}

export interface ValidationReport {
  e2e?: E2E;
  perf?: Perf;
  benchmark?: Benchmark;
}
