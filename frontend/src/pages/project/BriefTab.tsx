import { useCallback, useEffect, useState } from "react";
import { Copy, Download, RefreshCw, Sparkles } from "lucide-react";
import { api, Brief, downloadFile, errorMessage, formatDate, isStatus } from "../../api";
import { Alert, Button, Card, Empty, Spinner, Textarea } from "../../ui";

interface Props {
  projectId: number;
  hasBrief: boolean;
  onChanged: () => void;
}

export default function BriefTab({ projectId, hasBrief, onChanged }: Props) {
  const [brief, setBrief] = useState<Brief | null>(null);
  const [loaded, setLoaded] = useState(false);
  const [edits, setEdits] = useState<Record<string, string>>({});
  const [preview, setPreview] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      const { data } = await api.get<Brief>(`/projects/${projectId}/brief`);
      setBrief(data);
      setEdits(data.sections);
    } catch (e) {
      if (isStatus(e, 404)) setBrief(null);
      else setError(errorMessage(e));
    } finally {
      setLoaded(true);
    }
  }, [projectId]);

  useEffect(() => {
    if (hasBrief) {
      load();
    } else {
      setBrief(null);
      setLoaded(true); // no request when the project has no brief yet
    }
  }, [hasBrief, load]);

  async function run(action: () => Promise<void>, success?: string) {
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      await action();
      if (success) setMessage(success);
      onChanged();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  function generate() {
    if (brief && !window.confirm("Generating again replaces your edits. Continue?")) return;
    run(async () => {
      const { data } = await api.post<Brief>(`/projects/${projectId}/brief`);
      setBrief(data);
      setEdits(data.sections);
    }, "Brief generated from the current requirements and answers.");
  }

  function save() {
    run(async () => {
      const { data } = await api.put<Brief>(`/projects/${projectId}/brief`, { sections: edits });
      setBrief(data);
      setEdits(data.sections);
    }, `Saved as revision ${brief ? brief.revision + 1 : 1}.`);
  }

  function copy() {
    if (!brief) return;
    const text = brief.section_titles.map(({ key, label }) => `${label}\n${edits[key] ?? ""}`).join("\n\n");
    navigator.clipboard.writeText(text).then(
      () => setMessage("Brief copied to the clipboard."),
      () => setError("Copying is blocked in this browser. Select the text and copy it manually."),
    );
  }

  function exportPdf() {
    run(() => downloadFile(`/projects/${projectId}/brief/export`, `brief-${projectId}.pdf`), "PDF downloaded.");
  }

  if (!loaded) return <Spinner />;

  if (!brief) {
    return (
      <Empty title="No brief yet">
        <p className="mb-4">A brief is built from confirmed requirements. Unresolved items stay marked "To be confirmed".</p>
        <Button onClick={generate} disabled={busy}><Sparkles className="h-4 w-4" /> Generate brief</Button>
        {error && <div className="mt-4"><Alert>{error}</Alert></div>}
      </Empty>
    );
  }

  const dirty = JSON.stringify(edits) !== JSON.stringify(brief.sections);

  return (
    <div className="space-y-5">
      {error && <Alert>{error}</Alert>}
      {message && <Alert tone="success">{message}</Alert>}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-sm text-charcoal/70">Revision {brief.revision} · updated {formatDate(brief.updated_at)}</p>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" onClick={() => setPreview((v) => !v)}>{preview ? "Edit sections" : "Preview brief"}</Button>
          <Button variant="outline" onClick={copy}><Copy className="h-4 w-4" /> Copy</Button>
          <Button variant="outline" onClick={exportPdf} disabled={busy}><Download className="h-4 w-4" /> Export PDF</Button>
          <Button variant="ghost" onClick={generate} disabled={busy}><RefreshCw className="h-4 w-4" /> Regenerate</Button>
          {!preview && <Button onClick={save} disabled={busy || !dirty}>Save changes</Button>}
        </div>
      </div>

      {preview ? (
        <Card className="space-y-5 bg-white">
          {brief.section_titles.map(({ key, label }) => (
            <section key={key}>
              <h2 className="text-lg text-forest">{label}</h2>
              <p className="mt-1 whitespace-pre-line text-sm">{edits[key]}</p>
            </section>
          ))}
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {brief.section_titles.map(({ key, label }) => {
            const isPending = key === "pending";
            return (
              <Card key={key} className={isPending ? "border-gold md:col-span-2" : ""}>
                <label className="block space-y-2">
                  <span className="font-serif text-lg text-forest">{label}</span>
                  <Textarea
                    rows={key === "overview" ? 2 : 4}
                    value={edits[key] ?? ""}
                    onChange={(e) => setEdits({ ...edits, [key]: e.target.value })}
                  />
                </label>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
