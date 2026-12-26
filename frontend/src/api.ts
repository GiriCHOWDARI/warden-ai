import type { AnalyzeRequest, AnalyzeResponse } from "./types";

export class ApiError extends Error {
  readonly status?: number;

  constructor(message: string, status?: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

/**
 * Same-origin by default: the built frontend is served by the Warden
 * FastAPI app itself (see main.py's StaticFiles mount), so relative URLs
 * just work both in production and through Vite's dev proxy.
 */
export async function analyze(req: AnalyzeRequest): Promise<AnalyzeResponse> {
  let res: Response;
  try {
    res = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(req),
    });
  } catch {
    throw new ApiError("Could not reach the Warden API. Is it running?");
  }

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (Array.isArray(body?.detail)) {
        detail = body.detail
          .map((d: { loc?: string[]; msg?: string }) =>
            d.loc ? `${d.loc.join(".")}: ${d.msg}` : d.msg,
          )
          .join("; ");
      } else if (typeof body?.detail === "string") {
        detail = body.detail;
      }
    } catch {
      // response wasn't JSON; keep the generic message
    }
    throw new ApiError(detail, res.status);
  }

  return (await res.json()) as AnalyzeResponse;
}
