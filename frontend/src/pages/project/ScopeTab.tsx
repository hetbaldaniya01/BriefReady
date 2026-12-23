import { FormEvent, useCallback, useEffect, useState } from "react";
import { api, errorMessage, formatDate, ScopeChange } from "../../api";
import { Alert, Button, Card, ClassBadge, Empty, Spinner, Textarea } from "../../ui";

interface Props {
  projectId: number;
  onChanged: () => void;
}

export default function ScopeTab({ projectId, onChanged }: Props) {
  const [history, setHistory] = useState<ScopeChange[] | null>(null);
  const [text, setText] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    return api.get<ScopeChange[]>(`/projects/${projectId}/scope-changes`)
      .then((r) => { setHistory(r.data); setError(null); })
      .catch((e) => setError(errorMessage(e)));
  }, [projectId]);

  useEffect(() => { load(); }, [load]);

  async function compare(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!text.trim()) return setError("Paste the new request first.");
    setBusy(true);
    setError(null);
    try {
      await api.post<ScopeChange>(`/projects/${projectId}/compare-scope`, { request_text: text });
      setText("");
      await load();
      onChanged();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  if (!history && !error) return <Spinner />;
  const latest = history?.[0];
  const result = latest?.result;

  return (
    <div className="space-y-6">
      {error && <Alert>{error}</Alert>}

      <Card>
        <h2 className="text-lg text-forest">Compare a new request against the approved scope</h2>
        <p className="mb-4 mt-1 text-sm text-charcoal/70">Paste a follow-up request from the client. Nothing is approved automatically. Review each change, then update the brief and share it again.</p>
        <form onSubmit={compare} className="space-y-3">
          <Textarea rows={6} value={text} onChange={(e) => setText(e.target.value)} placeholder="Paste the new request here" />
          <Button type="submit" disabled={busy}>{busy ? "Comparing..." : "Compare scope"}</Button>
        </form>
      </Card>

      {latest && result && (
        <>
          <Alert tone={result.potential_scope_change ? "info" : "success"}>
            {result.potential_scope_change
              ? `Potential scope change: ${result.new.length} new, ${result.modified.length} modified, ${result.removed.length} removed.`
              : "No scope change detected. Every confirmed requirement still appears in the new request."}
            <span className="ml-2 text-xs opacity-70">Compared {formatDate(latest.created_at)}</span>
          </Alert>

          <div className="grid gap-4 md:grid-cols-2">
            <Card>
              <h3 className="mb-3 font-medium text-forest">New requirements ({result.new.length})</h3>
              {result.new.length === 0 && <p className="text-sm text-charcoal/60">None.</p>}
              {result.new.map((n, i) => (
                <div key={i} className="mb-3 rounded-xl bg-ivory p-3 text-sm">
                  <div className="mb-1 flex items-center gap-2"><ClassBadge value={n.classification} /><span>{n.title}</span></div>
                  {n.quotes.map((q, j) => <p key={j} className="italic text-charcoal/70">"{q}"</p>)}
                </div>
              ))}
            </Card>

            <Card>
              <h3 className="mb-3 font-medium text-forest">Removed from the request ({result.removed.length})</h3>
              {result.removed.length === 0 && <p className="text-sm text-charcoal/60">None.</p>}
              {result.removed.map((r, i) => (
                <div key={i} className="mb-3 rounded-xl bg-red-50 p-3 text-sm">
                  <p className="font-medium">{r.title}</p>
                  {r.quotes.map((q, j) => <p key={j} className="italic text-charcoal/70">"{q}"</p>)}
                </div>
              ))}
            </Card>

            <Card>
              <h3 className="mb-3 font-medium text-forest">Modified ({result.modified.length})</h3>
              {result.modified.length === 0 && <p className="text-sm text-charcoal/60">None.</p>}
              {result.modified.map((m, i) => (
                <div key={i} className="mb-3 rounded-xl bg-gold/10 p-3 text-sm">
                  <p className="font-medium">{m.title}</p>
                  <p className="text-charcoal/60">Before: {m.before.join(" / ") || "-"}</p>
                  <p className="text-charcoal/60">After: {m.after.quotes.join(" / ") || "-"}</p>
                </div>
              ))}
            </Card>

            <Card>
              <h3 className="mb-3 font-medium text-forest">Unchanged ({result.unchanged.length})</h3>
              {result.unchanged.length === 0 && <p className="text-sm text-charcoal/60">None.</p>}
              {result.unchanged.map((u, i) => (
                <p key={i} className="mb-2 text-sm">{u.title}</p>
              ))}
            </Card>
          </div>
        </>
      )}

      {history && history.length === 0 && <Empty title="No comparisons yet">Paste a follow-up request above to check it against the approved scope.</Empty>}

      {history && history.length > 1 && (
        <Card>
          <h3 className="mb-3 font-medium text-forest">Earlier comparisons</h3>
          <ul className="space-y-2 text-sm">
            {history.slice(1).map((h) => (
              <li key={h.id} className="text-charcoal/70">
                {formatDate(h.created_at)} · {h.result.potential_scope_change ? "changes found" : "no changes"} · "{h.request_text.slice(0, 80)}{h.request_text.length > 80 ? "..." : ""}"
              </li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}
