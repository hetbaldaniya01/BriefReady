import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, errorMessage, Question } from "../api";
import { Alert, Card, Empty, PageHeader, Spinner } from "../ui";
import { QuestionCard } from "./project/QuestionCard";

export default function Clarifications() {
  const [questions, setQuestions] = useState<Question[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    api.get<Question[]>("/questions", { params: { status: "open" } })
      .then((r) => setQuestions(r.data))
      .catch((e) => setError(errorMessage(e)));
  }, []);

  useEffect(() => { load(); }, [load]);

  return (
    <div>
      <PageHeader title="Clarifications" subtitle="Open questions across all your projects. Answering one updates its requirement and the brief." />
      {error && <Alert>{error}</Alert>}
      {!questions && !error && <Spinner />}
      {questions && questions.length === 0 && (
        <Empty title="No open clarifications">Every question has been answered.</Empty>
      )}
      <div className="space-y-4">
        {questions?.map((q) => (
          <div key={q.id}>
            <p className="mb-1 text-xs text-charcoal/60">
              <Link className="text-forest hover:underline" to={`/app/projects/${q.project_id}?tab=clarifications`}>
                {q.project_name}
              </Link>
            </p>
            <QuestionCard question={q} onChanged={load} />
          </div>
        ))}
      </div>
      {questions && questions.length > 0 && <Card className="mt-6 text-sm text-charcoal/70">Answers are saved with their author and time, so the history stays visible.</Card>}
    </div>
  );
}
