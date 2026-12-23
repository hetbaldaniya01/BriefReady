import { useCallback, useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { ArrowLeft, RefreshCw } from "lucide-react";
import { api, errorMessage, formatDate, ProjectDetail } from "../../api";
import { Alert, Button, ClassBadge, Spinner, StatusBadge } from "../../ui";
import RequirementsTab from "./RequirementsTab";
import QuestionsTab from "./QuestionsTab";
import BriefTab from "./BriefTab";
import SharingTab from "./SharingTab";
import ScopeTab from "./ScopeTab";

const TABS = [
  { key: "requirements", label: "Requirements" },
  { key: "clarifications", label: "Clarifications" },
  { key: "brief", label: "Brief" },
  { key: "sharing", label: "Sharing" },
  { key: "scope", label: "Scope changes" },
] as const;

export default function ProjectPage() {
  const { id = "" } = useParams();
  const projectId = Number(id);
  const [params, setParams] = useSearchParams();
  const [project, setProject] = useState<ProjectDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [reanalysing, setReanalysing] = useState(false);
  const tab = params.get("tab") ?? "requirements";

  const load = useCallback(() => {
    return api.get<ProjectDetail>(`/projects/${projectId}`)
      .then((r) => { setProject(r.data); setError(null); })
      .catch((e) => setError(errorMessage(e)));
  }, [projectId]);

  useEffect(() => { load(); }, [load]);

  async function reanalyse() {
    setReanalysing(true);
    try {
      await api.post(`/projects/${projectId}/analyse`);
      await load();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setReanalysing(false);
    }
  }

  if (error && !project) {
    return (
      <div className="space-y-4">
        <Alert>{error}</Alert>
        <Link className="text-forest underline" to="/app/projects">Back to projects</Link>
      </div>
    );
  }
  if (!project) return <Spinner />;

  return (
    <div className="space-y-6">
      <Link to="/app/projects" className="inline-flex items-center gap-2 text-sm text-forest hover:underline">
        <ArrowLeft className="h-4 w-4" /> All projects
      </Link>

      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-3xl text-forest">{project.name}</h1>
          <p className="mt-1 text-sm text-charcoal/70">
            {project.client_name || "No client named"}
            {project.category && ` · ${project.category}`}
            {project.deadline && ` · deadline ${project.deadline}`}
            {project.analysed_at && ` · analysed ${formatDate(project.analysed_at)}`}
          </p>
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <StatusBadge value={project.status} />
            <span className="rounded-full border border-gold/40 px-2.5 py-0.5 text-xs">
              {project.analysis_mode === "ai" ? "AI-assisted analysis" : "Rules-only analysis"}
            </span>
            {(["confirmed", "unclear", "missing", "conflict"] as const).map((c) => (
              <span key={c} className="flex items-center gap-1.5 text-xs">
                <ClassBadge value={c} /> {project.counts[c]}
              </span>
            ))}
          </div>
        </div>
        <Button variant="outline" onClick={reanalyse} disabled={reanalysing}>
          <RefreshCw className="h-4 w-4" /> {reanalysing ? "Re-analysing..." : "Re-analyse request"}
        </Button>
      </div>

      {error && <Alert>{error}</Alert>}

      <details className="rounded-2xl border border-gold/30 bg-white/80 p-4">
        <summary className="cursor-pointer font-medium text-forest">Original request (exactly as submitted)</summary>
        <pre className="mt-3 max-h-80 overflow-auto whitespace-pre-wrap rounded-xl bg-ivory p-4 text-sm">{project.original_request}</pre>
      </details>

      <div className="flex gap-1 overflow-x-auto border-b border-gold/30">
        {TABS.map((t) => (
          <button
            key={t.key}
            onClick={() => setParams({ tab: t.key })}
            className={`whitespace-nowrap border-b-2 px-4 py-2.5 text-sm transition ${
              tab === t.key ? "border-forest font-medium text-forest" : "border-transparent text-charcoal/60 hover:text-forest"
            }`}
          >
            {t.label}
            {t.key === "clarifications" && project.open_questions > 0 && (
              <span className="ml-2 rounded-full bg-gold/20 px-2 text-xs text-[#7a6236]">{project.open_questions}</span>
            )}
          </button>
        ))}
      </div>

      {tab === "requirements" && <RequirementsTab projectId={projectId} onChanged={load} />}
      {tab === "clarifications" && <QuestionsTab projectId={projectId} onChanged={load} />}
      {tab === "brief" && <BriefTab projectId={projectId} hasBrief={project.has_brief} onChanged={load} />}
      {tab === "sharing" && <SharingTab projectId={projectId} onChanged={load} />}
      {tab === "scope" && <ScopeTab projectId={projectId} onChanged={load} />}
    </div>
  );
}
