import type { Finding } from "../types";
import { SeverityBadge } from "./SeverityBadge";

const SEVERITY_ORDER = ["critical", "high", "medium", "low", "info"] as const;

export function FindingsList({ findings }: { findings: Finding[] }) {
  if (findings.length === 0) {
    return (
      <p className="text-sm text-neutral-500">No findings — looks clean.</p>
    );
  }

  const sorted = [...findings].sort(
    (a, b) =>
      SEVERITY_ORDER.indexOf(a.severity) - SEVERITY_ORDER.indexOf(b.severity),
  );

  return (
    <ul className="flex flex-col gap-2">
      {sorted.map((f) => (
        <li
          key={f.id}
          className="rounded-lg border border-neutral-800 bg-neutral-900/60 p-3"
        >
          <div className="flex items-start justify-between gap-3">
            <p className="text-sm leading-snug text-neutral-200">
              {f.message}
            </p>
            <SeverityBadge severity={f.severity} />
          </div>
          <p className="mt-1.5 font-mono text-xs text-neutral-500">
            {f.file}
            {f.line != null ? `:${f.line}` : ""} · {f.rule_id}
          </p>
          {f.suggested_fix && (
            <p className="mt-1.5 text-xs text-emerald-400/90">
              → {f.suggested_fix}
            </p>
          )}
        </li>
      ))}
    </ul>
  );
}
