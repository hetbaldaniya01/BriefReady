import { FormEvent, useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, errorMessage, SharedView } from "../api";
import { Alert, Button, Card, ClassBadge, Field, Input, Spinner, StatusBadge, Textarea } from "../ui";

export default function ClientReview() {
  const { token = "" } = useParams();
  const [view, setView] = useState<SharedView | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [comment, setComment] = useState("");
  const [name, setName] = useState("");
  const [note, setNote] = useState("");

  const load = useCallback(() => {
    return api.get<SharedView>(`/shared/${token}`)
      .then((r) => { setView(r.data); setError(null); })
      .catch((e) => setError(errorMessage(e)));
  }, [token]);

  useEffect(() => { load(); }, [load]);

  async function act(action: () => Promise<unknown>, success: string) {
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      await action();
      setMessage(success);
      setComment("");
      setNote("");
      await load();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  function postComment(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!comment.trim()) return setError("Write a comment first.");
    act(() => api.post(`/shared/${token}/comments`, { body: comment, name: name || "Client" }), "Comment sent to the project owner.");
  }

  const shell = (children: React.ReactNode) => (
    <div className="min-h-screen bg-ivory">
      <header className="border-b border-gold/30 bg-forest px-6 py-4 text-ivory">
        <Link to="/" className="font-serif text-xl text-lightgold">BriefReady</Link>
        <span className="ml-3 text-sm text-ivory/70">Client review</span>
      </header>
      <main className="mx-auto max-w-4xl space-y-6 p-6">{children}</main>
    </div>
  );

  if (!view && error) return shell(<Alert>{error}</Alert>);
  if (!view) return shell(<div className="grid place-items-center py-20"><Spinner /></div>);

  const approved = view.share.status === "approved";
  const requirementsByClass = (["confirmed", "unclear", "missing", "conflict"] as const).map((cls) => ({
    cls,
    items: view.requirements.filter((r) => r.classification === cls),
  }));

  return shell(
    <>
      <Card>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h1 className="text-3xl text-forest">{view.project.name}</h1>
            <p className="text-sm text-charcoal/70">
              {view.project.client_name && `Prepared for ${view.project.client_name}`}
              {view.share.expires_at && ` · link valid until ${new Date(view.share.expires_at).toLocaleDateString()}`}
            </p>
          </div>
          <StatusBadge value={view.share.status} />
        </div>
        <p className="mt-4 text-sm text-charcoal/70">
          Review the brief, answer any open questions, then approve the scope or request changes. Items marked "To be confirmed" are still open.
        </p>
      </Card>

      {error && <Alert>{error}</Alert>}
      {message && <Alert tone="success">{message}</Alert>}

      {view.brief ? (
        <Card className="space-y-5">
          <h2 className="text-xl text-forest">Project brief <span className="text-sm font-normal text-charcoal/50">revision {view.brief.revision}</span></h2>
          {view.brief.section_titles.map(({ key, label }) => (
            <section key={key}>
              <h3 className="text-base font-semibold text-forest">{label}</h3>
              <p className="mt-1 whitespace-pre-line text-sm text-charcoal/85">{view.brief?.sections[key]}</p>
            </section>
          ))}
        </Card>
      ) : (
        <Alert tone="info">The owner has not published a brief yet.</Alert>
      )}

      <Card className="space-y-5">
        <h2 className="text-xl text-forest">Requirements</h2>
        {requirementsByClass.map(({ cls, items }) =>
          items.length === 0 ? null : (
            <div key={cls} className="space-y-2">
              <ClassBadge value={cls} />
              {items.map((r) => (
                <div key={r.id} className="rounded-xl border border-gold/20 p-3">
                  <p className="font-medium">{r.title}</p>
                  {r.description && <p className="text-sm text-charcoal/75">{r.description}</p>}
                  {r.evidence.map((q, i) => (
                    <blockquote key={i} className="mt-2 border-l-2 border-gold pl-3 text-sm italic text-charcoal/70">"{q}"</blockquote>
                  ))}
                </div>
              ))}
            </div>
          ),
        )}
      </Card>

      {view.questions.some((q) => q.status === "open") && (
        <section className="space-y-4">
          <h2 className="text-xl text-forest">Questions for you</h2>
          {view.questions.filter((q) => q.status === "open").map((q) => (
            <ClientQuestion key={q.id} token={token} question={q} onDone={load} />
          ))}
        </section>
      )}

      <Card className="space-y-4">
        <h2 className="text-xl text-forest">Comments</h2>
        {view.comments.length === 0 && <p className="text-sm text-charcoal/60">No comments yet.</p>}
        <ul className="space-y-3">
          {view.comments.map((c) => (
            <li key={c.id} className="rounded-xl bg-ivory p-3 text-sm">
              <p className="font-medium text-forest">
                {c.author_name} <span className="font-normal text-charcoal/50">({c.author_role === "owner" ? "project owner" : c.kind.replace("_", " ")})</span>
              </p>
              <p className="mt-1 whitespace-pre-line">{c.body}</p>
            </li>
          ))}
        </ul>
        {!approved && (
          <form onSubmit={postComment} className="space-y-3 border-t border-gold/20 pt-4">
            <Field label="Your name" hint="Optional">
              <Input value={name} onChange={(e) => setName(e.target.value)} />
            </Field>
            <Textarea rows={3} placeholder="Add a comment for the project owner" value={comment} onChange={(e) => setComment(e.target.value)} />
            <Button type="submit" variant="outline" disabled={busy}>Send comment</Button>
          </form>
        )}
      </Card>

      <Card className="space-y-4">
        <h2 className="text-xl text-forest">Your decision</h2>
        {approved ? (
          <Alert tone="success">You approved this scope{view.share.decided_at ? ` on ${new Date(view.share.decided_at).toLocaleDateString()}` : ""}.</Alert>
        ) : (
          <>
            <Field label="Note" hint="Required when requesting changes. Optional when approving.">
              <Textarea rows={3} value={note} onChange={(e) => setNote(e.target.value)} />
            </Field>
            <div className="flex flex-wrap gap-3">
              <Button disabled={busy} onClick={() => act(() => api.post(`/shared/${token}/approve`, { decision: "approved", note, name: name || "Client" }), "Scope approved. Thank you.")}>
                Approve scope
              </Button>
              <Button
                variant="outline"
                disabled={busy}
                onClick={() => {
                  if (!note.trim()) return setError("Describe the changes you need before sending.");
                  act(() => api.post(`/shared/${token}/approve`, { decision: "changes_requested", note, name: name || "Client" }), "Your change request has been sent.");
                }}
              >
                Request changes
              </Button>
            </div>
          </>
        )}
      </Card>
    </>,
  );
}

function ClientQuestion({ token, question, onDone }: { token: string; question: SharedView["questions"][number]; onDone: () => void }) {
  const [answer, setAnswer] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!answer.trim()) return setError("Write an answer first.");
    setBusy(true);
    setError(null);
    try {
      await api.post(`/shared/${token}/answers`, { question_id: question.id, answer, name: "Client" });
      setAnswer("");
      onDone();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card>
      <p className="font-medium text-forest">{question.text}</p>
      <form onSubmit={submit} className="mt-3 space-y-3">
        {error && <Alert>{error}</Alert>}
        <Textarea rows={2} value={answer} onChange={(e) => setAnswer(e.target.value)} placeholder="Your answer" />
        <Button type="submit" disabled={busy}>Send answer</Button>
      </form>
    </Card>
  );
}

