import { FormEvent, useCallback, useEffect, useState } from "react";
import { Copy, Link2, Ban } from "lucide-react";
import { api, errorMessage, formatDate, Share } from "../../api";
import { Alert, Button, Card, Empty, Field, Select, Spinner, StatusBadge, Textarea } from "../../ui";

interface Props {
  projectId: number;
  onChanged: () => void;
}

const KIND_LABEL: Record<string, string> = {
  comment: "Comment",
  approval: "Approval",
  change_request: "Change request",
  reply: "Owner reply",
};

export default function SharingTab({ projectId, onChanged }: Props) {
  const [shares, setShares] = useState<Share[] | null>(null);
  const [days, setDays] = useState("14");
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [replies, setReplies] = useState<Record<number, string>>({});
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    return api.get<Share[]>(`/projects/${projectId}/shares`)
      .then((r) => { setShares(r.data); setError(null); })
      .catch((e) => setError(errorMessage(e)));
  }, [projectId]);

  useEffect(() => { load(); }, [load]);

  async function run(action: () => Promise<unknown>, success?: string) {
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      await action();
      if (success) setMessage(success);
      await load();
      onChanged();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  function create(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    run(() => api.post(`/projects/${projectId}/share`, { days: Number(days) }), "Review link created. Copy it and send it to your client.");
  }

  function linkFor(token: string) {
    return `${window.location.origin}/review/${token}`;
  }

  async function copy(share: Share) {
    try {
      await navigator.clipboard.writeText(linkFor(share.token));
      setMessage("Review link copied.");
    } catch {
      setError("Copying is blocked in this browser. Select the link and copy it manually.");
    }
  }

  function reply(share: Share) {
    const body = (replies[share.id] ?? "").trim();
    if (!body) return setError("Write a reply first.");
    run(async () => {
      await api.post(`/projects/${projectId}/shares/${share.id}/comments`, { body });
      setReplies((r) => ({ ...r, [share.id]: "" }));
    }, "Reply sent.");
  }

  function revoke(share: Share) {
    if (!window.confirm("Revoke this link? The client will no longer be able to open it.")) return;
    run(() => api.post(`/projects/${projectId}/shares/${share.id}/revoke`), "Link revoked.");
  }

  if (!shares && !error) return <Spinner />;

  return (
    <div className="space-y-6">
      {error && <Alert>{error}</Alert>}
      {message && <Alert tone="success">{message}</Alert>}

      <Card>
        <form onSubmit={create} className="flex flex-wrap items-end gap-4">
          <Field label="Link valid for">
            <Select value={days} onChange={(e) => setDays(e.target.value)} className="!w-40">
              <option value="7">7 days</option>
              <option value="14">14 days</option>
              <option value="30">30 days</option>
            </Select>
          </Field>
          <Button type="submit" disabled={busy}><Link2 className="h-4 w-4" /> Create review link</Button>
          <p className="max-w-md text-sm text-charcoal/70">
            Clients can read the brief, comment, answer questions, request changes or approve. They never see your account details.
          </p>
        </form>
      </Card>

      {shares && shares.length === 0 && <Empty title="No review links yet">Generate the brief first, then create a link.</Empty>}

      {shares?.map((share) => (
        <Card key={share.id} className={share.revoked ? "opacity-60" : ""}>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge value={share.status} />
              {share.revoked && <span className="rounded-full bg-charcoal/10 px-2.5 py-0.5 text-xs">Revoked</span>}
              <span className="text-xs text-charcoal/60">Created {formatDate(share.created_at)} · expires {formatDate(share.expires_at)}</span>
            </div>
            {!share.revoked && (
              <Button variant="ghost" className="text-red-800" onClick={() => revoke(share)} disabled={busy}>
                <Ban className="h-4 w-4" /> Revoke
              </Button>
            )}
          </div>

          {!share.revoked && (
            <div className="mt-3 flex flex-wrap gap-2">
              <input readOnly value={linkFor(share.token)} className="min-w-[260px] flex-1 rounded-xl border border-gold/40 bg-white px-3 py-2 text-sm" />
              <Button variant="outline" onClick={() => copy(share)}><Copy className="h-4 w-4" /> Copy link</Button>
            </div>
          )}

          <div className="mt-5 space-y-3 border-t border-gold/20 pt-4">
            <h3 className="font-medium text-forest">Feedback</h3>
            {share.comments.length === 0 && <p className="text-sm text-charcoal/60">No feedback yet.</p>}
            {share.comments.map((c) => (
              <div key={c.id} className="rounded-xl bg-ivory p-3 text-sm">
                <p className="font-medium">
                  {c.author_name} <span className="font-normal text-charcoal/50">· {KIND_LABEL[c.kind] ?? c.kind} · {formatDate(c.created_at)}</span>
                </p>
                <p className="mt-1 whitespace-pre-line">{c.body}</p>
              </div>
            ))}
            {!share.revoked && (
              <div className="space-y-2">
                <Textarea
                  rows={2}
                  placeholder="Reply to the client"
                  value={replies[share.id] ?? ""}
                  onChange={(e) => setReplies((r) => ({ ...r, [share.id]: e.target.value }))}
                />
                <Button variant="outline" onClick={() => reply(share)} disabled={busy}>Send reply</Button>
              </div>
            )}
          </div>
        </Card>
      ))}
    </div>
  );
}
