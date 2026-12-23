import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Plus } from "lucide-react";
import { api, errorMessage, ProjectSummary } from "../api";
import { Alert, Button, Card, Empty, Input, PageHeader, Spinner, StatusBadge } from "../ui";

export default function ProjectsPage() {
  const [projects, setProjects] = useState<ProjectSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("all");

  useEffect(() => {
    api.get<ProjectSummary[]>("/projects").then((r) => setProjects(r.data)).catch((e) => setError(errorMessage(e)));
  }, []);

  const visible = useMemo(() => {
    if (!projects) return [];
    return projects.filter((p) => {
      const matchesText = `${p.name} ${p.client_name}`.toLowerCase().includes(query.toLowerCase());
      const matchesStatus = status === "all" || p.status === status;
      return matchesText && matchesStatus;
    });
  }, [projects, query, status]);

  return (
    <div>
      <PageHeader
        title="My Projects"
        subtitle="Each project keeps the original request, its analysis, brief and client feedback."
        actions={<Link to="/app/projects/new"><Button><Plus className="h-4 w-4" /> New analysis</Button></Link>}
      />
      {error && <Alert>{error}</Alert>}
      <div className="mb-5 flex flex-wrap gap-3">
        <div className="min-w-[220px] flex-1"><Input placeholder="Search by name or client" value={query} onChange={(e) => setQuery(e.target.value)} /></div>
        <select className="rounded-xl border border-gold/40 bg-white px-3 py-2 text-sm" value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="all">All statuses</option>
          <option value="analysed">Analysed</option>
          <option value="pending_review">Pending review</option>
          <option value="changes_requested">Changes requested</option>
          <option value="approved">Approved</option>
        </select>
      </div>

      {!projects && !error && <Spinner />}
      {projects && visible.length === 0 && (
        <Empty title={projects.length === 0 ? "No projects yet" : "No projects match"}>
          {projects.length === 0 && <Link className="text-forest underline" to="/app/projects/new">Analyse your first request</Link>}
        </Empty>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        {visible.map((p) => (
          <Link key={p.id} to={`/app/projects/${p.id}`}>
            <Card className="h-full transition hover:-translate-y-0.5 hover:shadow-md">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h2 className="text-lg text-forest">{p.name}</h2>
                  <p className="text-sm text-charcoal/60">{p.client_name || "No client named"}{p.category ? ` · ${p.category}` : ""}</p>
                </div>
                <StatusBadge value={p.status} />
              </div>
              <div className="mt-4 flex flex-wrap gap-2 text-xs">
                <span className="rounded-full bg-forest/10 px-2.5 py-1 text-forest">{p.counts.confirmed} confirmed</span>
                <span className="rounded-full bg-gold/15 px-2.5 py-1 text-[#7a6236]">{p.counts.unclear} unclear</span>
                <span className="rounded-full bg-charcoal/10 px-2.5 py-1">{p.counts.missing} missing</span>
                <span className="rounded-full bg-red-50 px-2.5 py-1 text-red-800">{p.counts.conflict} conflicts</span>
                <span className="rounded-full border border-gold/40 px-2.5 py-1">{p.open_questions} open questions</span>
              </div>
            </Card>
          </Link>
        ))}
      </div>
    </div>
  );
}
