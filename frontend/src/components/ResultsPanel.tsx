import { useState } from "react";
import type { Job } from "../types";
import { FindingsList } from "./FindingsList";

type Tab = "security" | "review" | "tests";

const COUNT_PILL =
  "rounded-full bg-neutral-800 px-1.5 py-0.5 text-[11px] text-neutral-400";

export function ResultsPanel({ job }: { job: Job }) {
  const [tab, setTab] = useState<Tab>("security");

  if (job.status === "failed") {
    return (
      <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-300">
        Analysis failed: {job.error ?? "unknown error"}
      </div>
    );
  }

  const securityCount = job.security?.findings.length ?? 0;
  const reviewCount = job.review?.findings.length ?? 0;
  const tests = job.tests;

  const tabs: { key: Tab; label: string; count: number }[] = [
    { key: "security", label: "Security", count: securityCount },
    { key: "review", label: "Review", count: reviewCount },
    { key: "tests", label: "Tests", count: tests?.tests_total ?? 0 },
  ];

  return (
    <div className="flex h-full flex-col">
      <div className="flex gap-1 border-b border-neutral-800 px-1">
        {tabs.map((t) => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            className={`flex items-center gap-1.5 rounded-t-md px-3 py-2 text-sm font-medium transition-colors ${
              tab === t.key
                ? "border-b-2 border-violet-500 text-white"
                : "text-neutral-400 hover:text-neutral-200"
            }`}
          >
            {t.label}
            <span className={COUNT_PILL}>{t.count}</span>
          </button>
        ))}
      </div>

      <div className="flex-1 overflow-y-auto p-4">
        {tab === "security" && job.security && (
          <div className="flex flex-col gap-4">
            <div className="flex gap-3 text-xs">
              <Stat label="Critical" value={job.security.critical_count} color="text-red-400" />
              <Stat label="High" value={job.security.high_count} color="text-orange-400" />
              <Stat label="Medium" value={job.security.medium_count} color="text-amber-400" />
              <Stat label="Low" value={job.security.low_count} color="text-sky-400" />
            </div>
            <FindingsList findings={job.security.findings} />
          </div>
        )}

        {tab === "review" && job.review && (
          <div className="flex flex-col gap-4">
            <p className="text-sm leading-relaxed text-neutral-300">
              {job.review.summary}
            </p>
            <FindingsList findings={job.review.findings} />
          </div>
        )}

        {tab === "tests" && (
          <div className="flex flex-col gap-4">
            {tests && tests.tests_total > 0 ? (
              <>
                <div className="flex gap-3 text-xs">
                  <Stat label="Total" value={tests.tests_total} color="text-neutral-300" />
                  <Stat label="Passed" value={tests.tests_passed} color="text-emerald-400" />
                  <Stat label="Failed" value={tests.tests_failed} color="text-red-400" />
                  <Stat
                    label="Pass rate"
                    value={`${Math.round(tests.pass_rate * 100)}%`}
                    color="text-neutral-300"
                  />
                </div>
                {tests.generated_code && (
                  <pre className="overflow-x-auto rounded-lg border border-neutral-800 bg-neutral-950 p-3 text-xs text-neutral-300">
                    {tests.generated_code}
                  </pre>
                )}
              </>
            ) : (
              <p className="text-sm text-neutral-500">
                No tests were generated for this submission.
              </p>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

function Stat({
  label,
  value,
  color,
}: {
  label: string;
  value: number | string;
  color: string;
}) {
  return (
    <div className="flex items-baseline gap-1.5">
      <span className={`font-mono font-semibold ${color}`}>{value}</span>
      <span className="text-neutral-500">{label}</span>
    </div>
  );
}
