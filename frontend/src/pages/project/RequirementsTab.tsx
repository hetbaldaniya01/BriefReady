import { FormEvent, useCallback, useEffect, useState } from "react";
import { Check, Pencil, Plus, Trash2, X } from "lucide-react";
import { Analysis, api, CATEGORIES, CLASSIFICATIONS, Classification, errorMessage, Requirement } from "../../api";
import { Alert, Button, Card, CLASS_META, ClassBadge, Empty, Field, Input, Select, Spinner, Textarea } from "../../ui";

interface Props {
  projectId: number;
  onChanged: () => void;
}

type Filter = "all" | Classification;

export default function RequirementsTab({ projectId, onChanged }: Props) {
  const [items, setItems] = useState<Requirement[] | null>(null);
  const [filter, setFilter] = useState<Filter>("all");
  const [error, setError] = useState<string | null>(null);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [draft, setDraft] = useState({ title: "", description: "", category: "" });
  const [pending, setPending] = useState<{ id: number; to: Classification } | null>(null);
  const [adding, setAdding] = useState(false);
  const [newItem, setNewItem] = useState({ title: "", description: "", category: "feature", classification: "confirmed" });
  const [busy, setBusy] = useState(false);

  const reload = useCallback(async () => {
    try {
      const { data } = await api.get<Analysis>(`/projects/${projectId}/analysis`);
      setItems(data.requirements);
      setError(null);
    } catch (e) {
      setError(errorMessage(e));
    }
  }, [projectId]);

  useEffect(() => { reload(); }, [reload]);

  async function act(action: () => Promise<unknown>) {
    setBusy(true);
    setError(null);
    try {
      await action();
      await reload();
      onChanged();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  function startEdit(r: Requirement) {
    setEditingId(r.id);
    setDraft({ title: r.title, description: r.description, category: r.category });
  }

  function saveEdit(id: number) {
    if (!draft.title.trim()) return setError("A requirement needs a title.");
    act(async () => {
      await api.put(`/requirements/${id}`, draft);
      setEditingId(null);
    });
  }

  function confirmReclassify(r: Requirement) {
    if (!pending) return;
    act(async () => {
      await api.put(`/requirements/${r.id}`, { classification: pending.to, confirm_classification_change: true });
      setPending(null);
    });
  }

  function remove(r: Requirement) {
    if (!window.confirm(`Delete "${r.title}"? This cannot be undone.`)) return;
    act(() => api.delete(`/requirements/${r.id}`));
  }

  function addRequirement(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!newItem.title.trim()) return setError("Give the requirement a title.");
    act(async () => {
      await api.post(`/projects/${projectId}/requirements`, newItem);
      setNewItem({ title: "", description: "", category: "feature", classification: "confirmed" });
      setAdding(false);
    });
  }

  if (!items && !error) return <Spinner />;
  const visible = (items ?? []).filter((r) => filter === "all" || r.classification === filter);

  return (
    <div className="space-y-5">
      {error && <Alert>{error}</Alert>}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          {(["all", ...CLASSIFICATIONS] as Filter[]).map((f) => {
            const count = f === "all" ? items?.length ?? 0 : items?.filter((r) => r.classification === f).length ?? 0;
            return (
              <button
                key={f}
                onClick={() => setFilter(f)}
                className={`rounded-full border px-3 py-1 text-sm transition ${
                  filter === f ? "border-forest bg-forest text-ivory" : "border-gold/40 bg-white hover:border-forest"
                }`}
              >
                {f === "all" ? "All" : CLASS_META[f].label} ({count})
              </button>
            );
          })}
        </div>
        <Button variant="outline" onClick={() => setAdding((v) => !v)}><Plus className="h-4 w-4" /> Add requirement</Button>
      </div>

      {adding && (
        <Card>
          <form onSubmit={addRequirement} className="grid gap-4 md:grid-cols-2">
            <Field label="Title"><Input value={newItem.title} onChange={(e) => setNewItem({ ...newItem, title: e.target.value })} /></Field>
            <Field label="Category">
              <Select value={newItem.category} onChange={(e) => setNewItem({ ...newItem, category: e.target.value })}>
                {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
              </Select>
            </Field>
            <Field label="Classification">
              <Select value={newItem.classification} onChange={(e) => setNewItem({ ...newItem, classification: e.target.value })}>
                {CLASSIFICATIONS.map((c) => <option key={c} value={c}>{CLASS_META[c].label}</option>)}
              </Select>
            </Field>
            <Field label="Description"><Input value={newItem.description} onChange={(e) => setNewItem({ ...newItem, description: e.target.value })} /></Field>
            <div className="md:col-span-2 flex gap-2">
              <Button type="submit" disabled={busy}>Save requirement</Button>
              <Button variant="ghost" type="button" onClick={() => setAdding(false)}>Cancel</Button>
            </div>
          </form>
        </Card>
      )}

      {visible.length === 0 && (
        <Empty title={items?.length ? "Nothing in this filter" : "No requirements yet"}>
          Add one manually, or re-analyse the original request.
        </Empty>
      )}

      <div className="space-y-4">
        {visible.map((r) => {
          const last = r.history[r.history.length - 1];
          return (
            <Card key={r.id}>
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <ClassBadge value={r.classification} />
                <span className="rounded-full border border-gold/40 px-2.5 py-0.5 capitalize">{r.category}</span>
                <span className="rounded-full bg-ivory px-2.5 py-0.5 text-charcoal/60">
                  {r.origin === "ai" ? "Extracted" : r.origin === "rules" ? "Rules" : "Manual"}
                </span>
                {r.user_edited && <span className="rounded-full bg-gold/15 px-2.5 py-0.5 text-[#7a6236]">Edited by owner</span>}
                <span className="ml-auto text-charcoal/50">confidence {Math.round(r.confidence * 100)}%</span>
              </div>

              {editingId === r.id ? (
                <div className="mt-4 grid gap-3 md:grid-cols-2">
                  <Field label="Title"><Input value={draft.title} onChange={(e) => setDraft({ ...draft, title: e.target.value })} /></Field>
                  <Field label="Category">
                    <Select value={draft.category} onChange={(e) => setDraft({ ...draft, category: e.target.value })}>
                      {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
                    </Select>
                  </Field>
                  <div className="md:col-span-2">
                    <Field label="Description"><Textarea rows={2} value={draft.description} onChange={(e) => setDraft({ ...draft, description: e.target.value })} /></Field>
                  </div>
                  <div className="md:col-span-2 flex gap-2">
                    <Button onClick={() => saveEdit(r.id)} disabled={busy}><Check className="h-4 w-4" /> Save</Button>
                    <Button variant="ghost" onClick={() => setEditingId(null)}><X className="h-4 w-4" /> Cancel</Button>
                  </div>
                </div>
              ) : (
                <>
                  <h3 className="mt-3 text-lg text-forest">{r.title}</h3>
                  {r.description && <p className="mt-1 text-sm text-charcoal/80">{r.description}</p>}
                  {r.explanation && <p className="mt-1 text-xs text-charcoal/55">{r.explanation}</p>}
                  {r.evidence.map((q, i) => (
                    <blockquote key={i} className="mt-3 border-l-4 border-gold bg-ivory px-3 py-2 text-sm italic text-charcoal/80">
                      "{q.quote}"
                    </blockquote>
                  ))}
                  {last && (
                    <p className="mt-2 text-xs text-charcoal/50">
                      Last change: {last.from} → {last.to} ({last.reason})
                    </p>
                  )}
                </>
              )}

              {editingId !== r.id && (
                <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-gold/20 pt-4">
                  <Button variant="ghost" onClick={() => startEdit(r)}><Pencil className="h-4 w-4" /> Edit</Button>
                  {pending?.id === r.id ? (
                    <div className="flex flex-wrap items-center gap-2 rounded-xl bg-gold/10 px-3 py-2 text-sm">
                      <span>Change to <strong>{CLASS_META[pending.to].label}</strong>? This updates the brief.</span>
                      <Button onClick={() => confirmReclassify(r)} disabled={busy}>Confirm change</Button>
                      <Button variant="ghost" onClick={() => setPending(null)}>Cancel</Button>
                    </div>
                  ) : (
                    <Select
                      aria-label="Change classification"
                      className="!w-auto"
                      value={r.classification}
                      onChange={(e) => setPending({ id: r.id, to: e.target.value as Classification })}
                    >
                      {CLASSIFICATIONS.map((c) => <option key={c} value={c}>{CLASS_META[c].label}</option>)}
                    </Select>
                  )}
                  <Button variant="ghost" className="ml-auto text-red-800" onClick={() => remove(r)}>
                    <Trash2 className="h-4 w-4" /> Delete
                  </Button>
                </div>
              )}
            </Card>
          );
        })}
      </div>
    </div>
  );
}
