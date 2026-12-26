export type Severity = "critical" | "high" | "medium" | "low" | "info";

export interface Finding {
  id: string;
  category: "security" | "review" | "test";
  rule_id: string;
  severity: Severity;
  message: string;
  file: string;
  line: number | null;
  suggested_fix: string | null;
}

export interface ReviewResult {
  summary: string;
  findings: Finding[];
}

export interface TestSuiteResult {
  generated_code: string;
  tests_total: number;
  tests_passed: number;
  tests_failed: number;
  pass_rate: number;
}

export interface SecurityReport {
  findings: Finding[];
  critical_count: number;
  high_count: number;
  medium_count: number;
  low_count: number;
}

export interface Job {
  id: string;
  status: "queued" | "running" | "done" | "failed";
  review: ReviewResult | null;
  tests: TestSuiteResult | null;
  security: SecurityReport | null;
  error: string | null;
}

export interface AnalyzeRequest {
  source_path: string;
  language: string;
  content: string;
  requirements_txt?: string | null;
}

export interface AnalyzeResponse {
  job: Job;
}
