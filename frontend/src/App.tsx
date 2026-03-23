// ===== FILE: src/App.tsx =====
import { useMemo, useState } from "react";
import { AlertTriangle, CheckCircle2, RefreshCw, ShieldCheck, XCircle } from "lucide-react";

type ReliabilityLevel = "low" | "medium" | "high";
type SeverityLevel = "low" | "medium" | "high";

type MedicationReconcileRequest = {
  patient_context: {
    age?: number;
    conditions: string[];
    recent_labs: Record<string, string | number>;
  };
  sources: Array<{
    system: string;
    medication: string;
    last_updated?: string;
    last_filled?: string;
    source_reliability: ReliabilityLevel;
  }>;
};

type MedicationReconcileResponse = {
  reconciled_medication: string;
  confidence_score: number;
  reasoning: string;
  recommended_actions: string[];
  clinical_safety_check: "PASSED" | "REVIEW";
};

type DataQualityRequest = {
  demographics: Record<string, string>;
  medications: string[];
  allergies: string[];
  conditions: string[];
  vital_signs: Record<string, string | number>;
  last_updated: string;
};

type DataQualityIssue = {
  field: string;
  issue: string;
  severity: SeverityLevel;
};

type DataQualityResponse = {
  overall_score: number;
  breakdown: Record<string, number>;
  issues_detected: DataQualityIssue[];
};

const DEFAULT_API_BASE = "http://127.0.0.1:8000";
const DEFAULT_API_KEY = "supersecret123";

const defaultReconcilePayload: MedicationReconcileRequest = {
  patient_context: {
    age: 67,
    conditions: ["Type 2 Diabetes", "Hypertension"],
    recent_labs: { eGFR: 45 },
  },
  sources: [
    {
      system: "Hospital EHR",
      medication: "Metformin 1000mg twice daily",
      last_updated: "2024-10-15",
      source_reliability: "high",
    },
    {
      system: "Primary Care",
      medication: "Metformin 500mg twice daily",
      last_updated: "2026-03-10",
      source_reliability: "high",
    },
    {
      system: "Pharmacy",
      medication: "Metformin 1000mg daily",
      last_filled: "2026-03-12",
      source_reliability: "medium",
    },
  ],
};

const defaultQualityPayload: DataQualityRequest = {
  demographics: { name: "John Doe", dob: "1955-03-15", gender: "M" },
  medications: ["Metformin 500mg", "Lisinopril 10mg"],
  allergies: [],
  conditions: ["Type 2 Diabetes"],
  vital_signs: { blood_pressure: "340/180", heart_rate: 72 },
  last_updated: "2024-06-15",
};

function safeParse<T>(value: string, fallback: T): T {
  try {
    return JSON.parse(value) as T;
  } catch {
    return fallback;
  }
}

function cardClass(): string {
  return "rounded-3xl border border-slate-200 bg-white shadow-sm";
}

function buttonClass(kind: "primary" | "secondary" | "danger" = "primary", disabled = false): string {
  const base = "inline-flex items-center justify-center rounded-2xl px-4 py-2.5 text-sm font-medium transition";
  const styles = {
    primary: "bg-slate-900 text-white hover:bg-slate-800",
    secondary: "border border-slate-300 bg-white text-slate-800 hover:bg-slate-50",
    danger: "bg-red-600 text-white hover:bg-red-500",
  };
  return `${base} ${styles[kind]}${disabled ? " cursor-not-allowed opacity-50" : ""}`;
}

function pillClass(kind: "neutral" | "green" | "amber" | "red" | "dark" = "neutral"): string {
  const styles = {
    neutral: "border border-slate-200 bg-slate-100 text-slate-700",
    green: "border border-green-200 bg-green-100 text-green-800",
    amber: "border border-amber-200 bg-amber-100 text-amber-800",
    red: "border border-red-200 bg-red-100 text-red-800",
    dark: "bg-slate-900 text-white",
  };
  return `inline-flex items-center rounded-full px-3 py-1 text-xs font-medium ${styles[kind]}`;
}

function textTone(score: number): string {
  if (score >= 80) return "text-green-700";
  if (score >= 60) return "text-amber-700";
  return "text-red-700";
}

function progressTone(score: number): string {
  if (score >= 80) return "bg-green-500";
  if (score >= 60) return "bg-amber-500";
  return "bg-red-500";
}

function labelForScore(score: number): string {
  if (score >= 80) return "Strong";
  if (score >= 60) return "Moderate";
  return "Weak";
}

function ProgressBar({ value }: { value: number }): JSX.Element {
  const safeValue = Math.max(0, Math.min(100, value));
  return (
    <div className="h-3 w-full overflow-hidden rounded-full bg-slate-200">
      <div className={`h-full rounded-full transition-all ${progressTone(safeValue)}`} style={{ width: `${safeValue}%` }} />
    </div>
  );
}

function SectionHeader({ title, subtitle }: { title: string; subtitle?: string }): JSX.Element {
  return (
    <div className="space-y-1">
      <h2 className="text-lg font-semibold text-slate-900">{title}</h2>
      {subtitle ? <p className="text-sm text-slate-500">{subtitle}</p> : null}
    </div>
  );
}

async function postJson<TResponse>(
  apiBase: string,
  apiKey: string,
  path: string,
  payload: unknown
): Promise<TResponse> {
  const response = await fetch(`${apiBase}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "x-api-key": apiKey,
    },
    body: JSON.stringify(payload),
  });

  const text = await response.text();
  let data: unknown;

  try {
    data = JSON.parse(text);
  } catch {
    data = { detail: text || "Unknown server response" };
  }

  if (!response.ok) {
    const detail = typeof data === "object" && data !== null && "detail" in data
      ? String((data as { detail: unknown }).detail)
      : "Request failed";
    throw new Error(detail);
  }

  return data as TResponse;
}

export default function App(): JSX.Element {
  const [tab, setTab] = useState<"reconcile" | "quality">("reconcile");
  const [apiBase, setApiBase] = useState<string>(DEFAULT_API_BASE);
  const [apiKey, setApiKey] = useState<string>(DEFAULT_API_KEY);

  const [reconcileJson, setReconcileJson] = useState<string>(JSON.stringify(defaultReconcilePayload, null, 2));
  const [qualityJson, setQualityJson] = useState<string>(JSON.stringify(defaultQualityPayload, null, 2));

  const [reconcileResult, setReconcileResult] = useState<MedicationReconcileResponse | null>(null);
  const [qualityResult, setQualityResult] = useState<DataQualityResponse | null>(null);

  const [reconcileDecision, setReconcileDecision] = useState<"approved" | "rejected" | null>(null);
  const [qualityDecision, setQualityDecision] = useState<"accepted" | "needs_review" | null>(null);

  const [reconcileError, setReconcileError] = useState<string>("");
  const [qualityError, setQualityError] = useState<string>("");

  const [loadingReconcile, setLoadingReconcile] = useState<boolean>(false);
  const [loadingQuality, setLoadingQuality] = useState<boolean>(false);

  const parsedReconcile = useMemo(() => safeParse<MedicationReconcileRequest | null>(reconcileJson, null), [reconcileJson]);
  const parsedQuality = useMemo(() => safeParse<DataQualityRequest | null>(qualityJson, null), [qualityJson]);

  async function handleReconcile(): Promise<void> {
    setLoadingReconcile(true);
    setReconcileError("");
    setReconcileDecision(null);
    try {
      const payload = JSON.parse(reconcileJson) as MedicationReconcileRequest;
      const data = await postJson<MedicationReconcileResponse>(apiBase, apiKey, "/api/reconcile/medication", payload);
      setReconcileResult(data);
    } catch (err) {
      setReconcileResult(null);
      setReconcileError(err instanceof Error ? err.message : "Failed to reconcile medication");
    } finally {
      setLoadingReconcile(false);
    }
  }

  async function handleQuality(): Promise<void> {
    setLoadingQuality(true);
    setQualityError("");
    setQualityDecision(null);
    try {
      const payload = JSON.parse(qualityJson) as DataQualityRequest;
      const data = await postJson<DataQualityResponse>(apiBase, apiKey, "/api/validate/data-quality", payload);
      setQualityResult(data);
    } catch (err) {
      setQualityResult(null);
      setQualityError(err instanceof Error ? err.message : "Failed to validate data quality");
    } finally {
      setLoadingQuality(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 px-4 py-6 md:px-8 md:py-10">
      <div className="mx-auto max-w-7xl space-y-8">
        <div className="grid gap-6 lg:grid-cols-[1.35fr_0.65fr]">
          <div className={cardClass()}>
            <div className="space-y-4 p-6 md:p-8">
              <span className={pillClass("dark")}>Clinical Data Reconciliation Engine</span>
              <div className="space-y-2">
                <h1 className="text-3xl font-bold tracking-tight text-slate-900 md:text-4xl">
                  Frontend dashboard for medication reconciliation and patient data quality review
                </h1>
                <p className="max-w-3xl text-sm leading-6 text-slate-600 md:text-base">
                  Paste JSON, call your FastAPI backend, inspect results, and record review decisions.
                </p>
              </div>
            </div>
          </div>

          <div className={cardClass()}>
            <div className="space-y-4 p-6">
              <SectionHeader title="Connection Settings" subtitle="Point the UI to your local FastAPI backend." />
              <div className="space-y-2">
                <label className="text-sm font-medium text-slate-700">API Base URL</label>
                <input
                  className="w-full rounded-2xl border border-slate-300 bg-white px-4 py-2.5 text-sm outline-none transition focus:border-slate-400"
                  value={apiBase}
                  onChange={(e) => setApiBase(e.target.value)}
                />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium text-slate-700">API Key</label>
                <input
                  className="w-full rounded-2xl border border-slate-300 bg-white px-4 py-2.5 text-sm outline-none transition focus:border-slate-400"
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                />
              </div>
              <div className="rounded-2xl border border-slate-200 bg-slate-100 p-3 text-xs leading-5 text-slate-600">
                Default config expects FastAPI at <code>http://127.0.0.1:8000</code> with your local API key.
              </div>
            </div>
          </div>
        </div>

        <div className="inline-flex rounded-3xl border border-slate-200 bg-white p-1 shadow-sm">
          <button
            onClick={() => setTab("reconcile")}
            className={`rounded-2xl px-4 py-2 text-sm font-medium transition ${tab === "reconcile" ? "bg-slate-900 text-white" : "text-slate-600 hover:bg-slate-100"}`}
          >
            Medication Reconciliation
          </button>
          <button
            onClick={() => setTab("quality")}
            className={`rounded-2xl px-4 py-2 text-sm font-medium transition ${tab === "quality" ? "bg-slate-900 text-white" : "text-slate-600 hover:bg-slate-100"}`}
          >
            Data Quality Validation
          </button>
        </div>

        {tab === "reconcile" ? (
          <div className="grid gap-6 xl:grid-cols-[1fr_1fr]">
            <div className={cardClass()}>
              <div className="space-y-4 p-6">
                <SectionHeader title="Reconciliation Request" subtitle="Edit the JSON payload sent to /api/reconcile/medication." />
                <textarea
                  value={reconcileJson}
                  onChange={(e) => setReconcileJson(e.target.value)}
                  className="min-h-[460px] w-full rounded-2xl border border-slate-300 bg-white p-4 font-mono text-sm outline-none focus:border-slate-400"
                />
                <div className="flex flex-wrap gap-3">
                  <button className={buttonClass("primary", loadingReconcile)} onClick={handleReconcile} disabled={loadingReconcile}>
                    {loadingReconcile ? <RefreshCw className="mr-2 h-4 w-4 animate-spin" /> : null}
                    Run Reconciliation
                  </button>
                  <button
                    className={buttonClass("secondary")}
                    onClick={() => {
                      setReconcileJson(JSON.stringify(defaultReconcilePayload, null, 2));
                      setReconcileResult(null);
                      setReconcileError("");
                      setReconcileDecision(null);
                    }}
                  >
                    Reset Sample
                  </button>
                </div>
                {!parsedReconcile ? <div className="rounded-2xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">Invalid JSON. Fix the payload before sending.</div> : null}
                {reconcileError ? <div className="rounded-2xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">{reconcileError}</div> : null}
              </div>
            </div>

            <div className="space-y-6">
              <div className={cardClass()}>
                <div className="space-y-5 p-6">
                  <div className="flex items-center justify-between gap-4">
                    <SectionHeader title="Reconciliation Result" />
                    {reconcileResult ? <span className={pillClass(reconcileResult.clinical_safety_check === "PASSED" ? "green" : "amber")}>{reconcileResult.clinical_safety_check}</span> : null}
                  </div>
                  {reconcileResult ? (
                    <>
                      <div className="rounded-2xl bg-slate-100 p-4">
                        <div className="text-sm text-slate-500">Selected Medication</div>
                        <div className="mt-1 text-xl font-semibold text-slate-900">{reconcileResult.reconciled_medication}</div>
                      </div>
                      <div className="space-y-2">
                        <div className="flex items-center justify-between text-sm">
                          <span className="text-slate-600">Confidence Score</span>
                          <span className={`font-medium ${textTone(reconcileResult.confidence_score * 100)}`}>
                            {(reconcileResult.confidence_score * 100).toFixed(0)}% · {labelForScore(reconcileResult.confidence_score * 100)}
                          </span>
                        </div>
                        <ProgressBar value={reconcileResult.confidence_score * 100} />
                      </div>
                      <div className="space-y-2">
                        <div className="text-sm font-medium text-slate-700">Reasoning</div>
                        <div className="rounded-2xl border border-slate-200 bg-white p-4 text-sm leading-6 text-slate-700">{reconcileResult.reasoning}</div>
                      </div>
                      <div className="space-y-2">
                        <div className="text-sm font-medium text-slate-700">Recommended Actions</div>
                        <div className="space-y-2">
                          {reconcileResult.recommended_actions.map((action, idx) => (
                            <div key={idx} className="rounded-2xl border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">{action}</div>
                          ))}
                        </div>
                      </div>
                    </>
                  ) : (
                    <div className="text-sm text-slate-500">No result yet. Run the endpoint to populate this panel.</div>
                  )}
                </div>
              </div>

              <div className={cardClass()}>
                <div className="space-y-4 p-6">
                  <SectionHeader title="Human Review Decision" />
                  <div className="flex flex-wrap gap-3">
                    <button className={buttonClass(reconcileDecision === "approved" ? "primary" : "secondary", !reconcileResult)} onClick={() => setReconcileDecision("approved")} disabled={!reconcileResult}>
                      <CheckCircle2 className="mr-2 h-4 w-4" /> Approve Suggestion
                    </button>
                    <button className={buttonClass(reconcileDecision === "rejected" ? "danger" : "secondary", !reconcileResult)} onClick={() => setReconcileDecision("rejected")} disabled={!reconcileResult}>
                      <XCircle className="mr-2 h-4 w-4" /> Reject Suggestion
                    </button>
                  </div>
                  <div className="rounded-2xl border border-slate-200 bg-slate-50 p-3 text-sm text-slate-600">
                    {reconcileDecision === "approved" && "Suggestion approved for downstream update workflow."}
                    {reconcileDecision === "rejected" && "Suggestion rejected and held for manual investigation."}
                    {!reconcileDecision && "Capture a reviewer decision after inspecting the result."}
                  </div>
                </div>
              </div>
            </div>
          </div>
        ) : (
          <div className="grid gap-6 xl:grid-cols-[1fr_1fr]">
            <div className={cardClass()}>
              <div className="space-y-4 p-6">
                <SectionHeader title="Data Quality Request" subtitle="Edit the JSON payload sent to /api/validate/data-quality." />
                <textarea
                  value={qualityJson}
                  onChange={(e) => setQualityJson(e.target.value)}
                  className="min-h-[460px] w-full rounded-2xl border border-slate-300 bg-white p-4 font-mono text-sm outline-none focus:border-slate-400"
                />
                <div className="flex flex-wrap gap-3">
                  <button className={buttonClass("primary", loadingQuality)} onClick={handleQuality} disabled={loadingQuality}>
                    {loadingQuality ? <RefreshCw className="mr-2 h-4 w-4 animate-spin" /> : null}
                    Validate Data Quality
                  </button>
                  <button
                    className={buttonClass("secondary")}
                    onClick={() => {
                      setQualityJson(JSON.stringify(defaultQualityPayload, null, 2));
                      setQualityResult(null);
                      setQualityError("");
                      setQualityDecision(null);
                    }}
                  >
                    Reset Sample
                  </button>
                </div>
                {!parsedQuality ? <div className="rounded-2xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">Invalid JSON. Fix the payload before sending.</div> : null}
                {qualityError ? <div className="rounded-2xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">{qualityError}</div> : null}
              </div>
            </div>

            <div className="space-y-6">
              <div className={cardClass()}>
                <div className="space-y-5 p-6">
                  <SectionHeader title="Overall Quality Score" />
                  {qualityResult ? (
                    <>
                      <div className="rounded-2xl bg-slate-100 p-4">
                        <div className="text-sm text-slate-500">Overall Score</div>
                        <div className={`mt-1 text-3xl font-semibold ${textTone(qualityResult.overall_score)}`}>{qualityResult.overall_score}</div>
                      </div>
                      <div className="grid gap-3 sm:grid-cols-2">
                        {Object.entries(qualityResult.breakdown).map(([key, value]) => (
                          <div key={key} className="rounded-2xl border border-slate-200 bg-white p-4">
                            <div className="mb-2 flex items-center justify-between gap-4">
                              <div className="text-sm font-medium capitalize text-slate-700">{key.replaceAll("_", " ")}</div>
                              <span className={pillClass(value >= 80 ? "green" : value >= 60 ? "amber" : "red")}>{value}</span>
                            </div>
                            <ProgressBar value={value} />
                          </div>
                        ))}
                      </div>
                    </>
                  ) : (
                    <div className="text-sm text-slate-500">No result yet. Run the endpoint to visualize quality scores.</div>
                  )}
                </div>
              </div>

              <div className={cardClass()}>
                <div className="space-y-4 p-6">
                  <SectionHeader title="Detected Issues" />
                  {qualityResult?.issues_detected.length ? (
                    <div className="space-y-3">
                      {qualityResult.issues_detected.map((issue, idx) => {
                        const severityKind = issue.severity === "high" ? "red" : issue.severity === "medium" ? "amber" : "neutral";
                        return (
                          <div key={idx} className="rounded-2xl border border-slate-200 bg-white p-4">
                            <div className="flex flex-wrap items-center gap-2">
                              <span className={pillClass(severityKind)}>{issue.severity}</span>
                              <span className="text-sm font-medium text-slate-800">{issue.field}</span>
                            </div>
                            <p className="mt-2 text-sm leading-6 text-slate-600">{issue.issue}</p>
                          </div>
                        );
                      })}
                    </div>
                  ) : qualityResult ? (
                    <div className="rounded-2xl border border-green-200 bg-green-50 p-4 text-sm text-green-700">No issues detected in this record.</div>
                  ) : (
                    <div className="text-sm text-slate-500">Issue cards will appear here after validation.</div>
                  )}
                </div>
              </div>

              <div className={cardClass()}>
                <div className="space-y-4 p-6">
                  <SectionHeader title="Reviewer Action" />
                  <div className="flex flex-wrap gap-3">
                    <button className={buttonClass(qualityDecision === "accepted" ? "primary" : "secondary", !qualityResult)} onClick={() => setQualityDecision("accepted")} disabled={!qualityResult}>
                      <ShieldCheck className="mr-2 h-4 w-4" /> Accept Report
                    </button>
                    <button className={buttonClass(qualityDecision === "needs_review" ? "danger" : "secondary", !qualityResult)} onClick={() => setQualityDecision("needs_review")} disabled={!qualityResult}>
                      <AlertTriangle className="mr-2 h-4 w-4" /> Flag for Review
                    </button>
                  </div>
                  <div className="rounded-2xl border border-slate-200 bg-slate-50 p-3 text-sm text-slate-600">
                    {qualityDecision === "accepted" && "Quality report accepted for follow-up workflow."}
                    {qualityDecision === "needs_review" && "Quality report flagged for additional review."}
                    {!qualityDecision && "Record the reviewer disposition after inspecting the score and issues."}
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}


