import { useState } from "react";
import { analyze, ApiError } from "./api";
import { ResultsPanel } from "./components/ResultsPanel";
import type { Job } from "./types";

const LANGUAGES = ["python", "javascript", "typescript", "go", "java"];

const SAMPLE_CODE = `import pickle

API_KEY = "sk-live-abc123def456ghi789jkl"

def load_session(data):
    # unsafe deserialization of untrusted input
    return pickle.loads(data)

def get_user(request):
    user_id = request.GET['id']
    query = "SELECT * FROM users WHERE id = " + user_id
    return query
`;

const SAMPLE_REQUIREMENTS = `django==2.0.1\nrequests==2.18.0\n`;

export default function App() {
  const [sourcePath, setSourcePath] = useState("app.py");
  const [language, setLanguage] = useState("python");
  const [code, setCode] = useState(SAMPLE_CODE);
  const [requirementsTxt, setRequirementsTxt] = useState(SAMPLE_REQUIREMENTS);
  const [job, setJob] = useState<Job | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!code.trim()) return;
    setLoading(true);
    setError(null);
    setJob(null);
    try {
      const { job } = await analyze({
        source_path: sourcePath || "app.py",
        language,
        content: code,
        requirements_txt: requirementsTxt.trim() || null,
      });
      setJob(job);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unexpected error.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-neutral-950">
      <header className="border-b border-neutral-800 px-6 py-4">
        <div className="mx-auto flex max-w-7xl items-center justify-between">
          <div>
            <h1 className="text-lg font-semibold tracking-tight text-white">
              🛡️ Warden
            </h1>
            <p className="text-xs text-neutral-500">
              Agentic code review, test generation &amp; security scanning
            </p>
          </div>
          <a
            href="/docs"
            className="text-xs text-neutral-500 underline-offset-2 hover:text-neutral-300 hover:underline"
          >
            API docs →
          </a>
        </div>
      </header>

      <main className="mx-auto grid w-full max-w-7xl flex-1 grid-cols-1 gap-6 p-6 lg:grid-cols-2">
        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <div className="flex gap-3">
            <label className="flex flex-1 flex-col gap-1 text-xs text-neutral-400">
              File path
              <input
                value={sourcePath}
                onChange={(e) => setSourcePath(e.target.value)}
                className="rounded-md border border-neutral-800 bg-neutral-900 px-3 py-1.5 font-mono text-sm text-neutral-200 outline-none focus:border-violet-500"
                placeholder="app.py"
              />
            </label>
            <label className="flex flex-col gap-1 text-xs text-neutral-400">
              Language
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="rounded-md border border-neutral-800 bg-neutral-900 px-3 py-1.5 text-sm text-neutral-200 outline-none focus:border-violet-500"
              >
                {LANGUAGES.map((l) => (
                  <option key={l} value={l}>
                    {l}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <label className="flex flex-1 flex-col gap-1 text-xs text-neutral-400">
            Source code
            <textarea
              value={code}
              onChange={(e) => setCode(e.target.value)}
              spellCheck={false}
              className="min-h-72 flex-1 resize-none rounded-md border border-neutral-800 bg-neutral-900 p-3 font-mono text-sm leading-relaxed text-neutral-200 outline-none focus:border-violet-500"
            />
          </label>

          <label className="flex flex-col gap-1 text-xs text-neutral-400">
            requirements.txt (optional — enables dependency CVE scanning)
            <textarea
              value={requirementsTxt}
              onChange={(e) => setRequirementsTxt(e.target.value)}
              spellCheck={false}
              rows={3}
              className="resize-none rounded-md border border-neutral-800 bg-neutral-900 p-3 font-mono text-sm text-neutral-200 outline-none focus:border-violet-500"
            />
          </label>

          <button
            type="submit"
            disabled={loading}
            className="rounded-md bg-violet-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? "Analyzing…" : "Run analysis"}
          </button>

          {error && (
            <p className="rounded-md border border-red-500/30 bg-red-500/10 px-3 py-2 text-sm text-red-300">
              {error}
            </p>
          )}
        </form>

        <section className="flex min-h-[32rem] flex-col rounded-lg border border-neutral-800 bg-neutral-900/40">
          {job ? (
            <ResultsPanel job={job} />
          ) : (
            <div className="flex flex-1 items-center justify-center p-8 text-center text-sm text-neutral-600">
              {loading
                ? "Running the pipeline — review, tests and security scanning…"
                : "Results will appear here after you run an analysis."}
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
