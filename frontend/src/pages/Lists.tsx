import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Download } from "lucide-react";
import { api, downloadFile, errorMessage, formatDate, ProjectSummary, Share } from "../api";
import { Alert, Button, Card, Empty, PageHeader, Spinner, StatusBadge } from "../ui";

export function SharedWithMe() {
  const [shares, setShares] = useState<Share[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.get<Share[]>("/shares").then((r) => setShares(r.data)).catch((e) => setError(errorMessage(e)));
  }, []);

  return (
    <div>
      <PageHeader title="Shared With Me" subtitle="Review links you have sent to clients, with their latest status and feedback." />
      {error && <Alert>{error}</Alert>}
      {!shares && !error && <Spinner />}
      {shares && shares.length === 0 && <Empty title="Nothing shared yet">Create a review link from a project's Sharing tab.</Empty>}
      <div className="grid gap-4 md:grid-cols-2">
        {shares?.map((s) => {
          const latest = s.comments[s.comments.length - 1];
          return (
            <Card key={s.id}>
              <div className="flex items-start justify-between gap-3">
                <div>
                  <Link className="text-lg text-forest hover:underline" to={`/app/projects/${s.project_id}?tab=sharing`}>{s.project_name}</Link>
                  <p className="text-xs text-charcoal/60">Sent {formatDate(s.created_at)} · expires {formatDate(s.expires_at)}</p>
                </div>
                <StatusBadge value={s.revoked ? "changes_requested" : s.status} />
              </div>
              <p className="mt-3 text-sm text-charcoal/70">{s.comments.length} feedback item{s.comments.length === 1 ? "" : "s"}</p>
              {latest && <p className="mt-2 border-l-2 border-gold pl-3 text-sm">{latest.author_name}: {latest.body}</p>}
            </Card>
          );
        })}
      </div>
    </div>
  );
}

export function ApprovedBriefs() {
  const [projects, setProjects] = useState<ProjectSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<number | null>(null);

  useEffect(() => {
    api.get<ProjectSummary[]>("/projects", { params: { status: "approved" } })
      .then((r) => setProjects(r.data))
      .catch((e) => setError(errorMessage(e)));
  }, []);

  async function exportPdf(p: ProjectSummary) {
    setBusy(p.id);
    try {
      await downloadFile(`/projects/${p.id}/brief/export`, `${p.name.replace(/\W+/g, "-")}-brief.pdf`);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(null);
    }
  }

  return (
    <div>
      <PageHeader title="Approved Briefs" subtitle="Scopes that a client has approved. Each can be exported as a PDF." />
      {error && <Alert>{error}</Alert>}
      {!projects && !error && <Spinner />}
      {projects && projects.length === 0 && <Empty title="No approved briefs yet">Approval happens when a client accepts the scope through their review link.</Empty>}
      <div className="grid gap-4 md:grid-cols-2">
        {projects?.map((p) => (
          <Card key={p.id}>
            <div className="flex items-start justify-between gap-3">
              <div>
                <h2 className="text-lg text-forest">{p.name}</h2>
                <p className="text-sm text-charcoal/60">{p.client_name || "No client named"} · updated {formatDate(p.updated_at)}</p>
              </div>
              <StatusBadge value={p.status} />
            </div>
            <div className="mt-4 flex flex-wrap gap-2">
              <Link to={`/app/projects/${p.id}?tab=brief`}><Button variant="outline">View brief</Button></Link>
              <Button onClick={() => exportPdf(p)} disabled={busy === p.id}>
                <Download className="h-4 w-4" /> {busy === p.id ? "Exporting..." : "Export PDF"}
              </Button>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
