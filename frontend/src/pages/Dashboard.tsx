import { useEffect, useState } from "react";
import { Award, CheckCircle2, FolderKanban, MessageCircle, Plus } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Link } from "react-router-dom";
import { api, DashboardData, errorMessage, formatDate } from "../api";
import { Alert, Button, Card, CLASS_META, PageHeader, Spinner, StatusBadge } from "../ui";

export default function Dashboard() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.get<DashboardData>("/dashboard").then((r) => setData(r.data)).catch((e) => setError(errorMessage(e)));
  }, []);

  if (error) return <Alert>{error}</Alert>;
  if (!data) return <Spinner />;

  const stats = [
    { label: "Total projects", value: data.stats.total_projects, icon: FolderKanban },
    { label: "Completed analyses", value: data.stats.completed_analyses, icon: CheckCircle2 },
    { label: "Pending clarifications", value: data.stats.pending_clarifications, icon: MessageCircle },
    { label: "Approved briefs", value: data.stats.approved_briefs, icon: Award },
  ];
  const chart = (["confirmed", "unclear", "missing", "conflict"] as const).map((key) => ({
    name: CLASS_META[key].label,
    total: data.classification_totals[key] ?? 0,
  }));

  return (
    <div>
      <PageHeader
        title="Dashboard"
        subtitle="Every figure below is read from your saved projects."
        actions={
          <>
            <Link to="/app/projects/new"><Button><Plus className="h-4 w-4" /> New analysis</Button></Link>
            <Link to="/app/clarifications"><Button variant="outline">Clarifications</Button></Link>
            <Link to="/app/approved"><Button variant="outline">Approved briefs</Button></Link>
          </>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {stats.map((s) => (
          <Card key={s.label}>
            <s.icon className="h-5 w-5 text-gold" />
            <p className="mt-3 text-3xl font-serif text-forest">{s.value}</p>
            <p className="text-sm text-charcoal/70">{s.label}</p>
          </Card>
        ))}
      </div>

      <div className="mt-6 grid gap-6 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <h2 className="mb-4 text-xl text-forest">Requirements by classification</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chart}>
                <CartesianGrid strokeDasharray="3 3" stroke="#B69A6244" />
                <XAxis dataKey="name" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="total" fill="#18352F" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card>
          <h2 className="mb-4 text-xl text-forest">Recent activity</h2>
          {data.activity.length === 0 ? (
            <p className="text-sm text-charcoal/60">No activity yet. Create a project to get started.</p>
          ) : (
            <ul className="space-y-3 text-sm">
              {data.activity.map((a) => (
                <li key={a.id} className="border-l-2 border-gold pl-3">
                  <p>{a.message}</p>
                  <p className="text-xs text-charcoal/50">{formatDate(a.created_at)}</p>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>

      <Card className="mt-6">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-xl text-forest">Recent projects</h2>
          <Link className="text-sm text-forest hover:underline" to="/app/projects">View all</Link>
        </div>
        {data.recent_projects.length === 0 ? (
          <p className="text-sm text-charcoal/60">You have no projects yet.</p>
        ) : (
          <ul className="divide-y divide-gold/20">
            {data.recent_projects.map((p) => (
              <li key={p.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div>
                  <Link className="font-medium text-forest hover:underline" to={`/app/projects/${p.id}`}>{p.name}</Link>
                  <p className="text-xs text-charcoal/60">{p.client_name || "No client named"} · {p.open_questions} open questions</p>
                </div>
                <StatusBadge value={p.status} />
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
