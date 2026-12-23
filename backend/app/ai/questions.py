from .schemas import Category, ClarificationQuestion, Classification, Priority, Requirement

MISSING_QUESTIONS = {
    Category.DEADLINE: "What is the delivery deadline?",
    Category.BUDGET: "What is the project budget?",
    Category.ACCEPTANCE: "What are the acceptance criteria?",
    Category.RESPONSIBILITY: "Who is responsible for each deliverable and piece of content?",
}
HIGH_PRIORITY_MISSING = set(MISSING_QUESTIONS)
PRIORITY_ORDER = {Priority.HIGH: 0, Priority.MEDIUM: 1, Priority.LOW: 2}


def _question_for(req: Requirement) -> ClarificationQuestion:
    if req.classification is Classification.CONFLICT:
        first = req.evidence[0].quote if req.evidence else req.title
        second = req.evidence[1].quote if len(req.evidence) > 1 else ""
        text = f'"{first}" and "{second}" conflict. Which one is correct?'
        priority = Priority.HIGH
    elif req.classification is Classification.MISSING:
        text = MISSING_QUESTIONS.get(req.category, f"Please provide the {req.category.value} details.")
        priority = Priority.HIGH if req.category in HIGH_PRIORITY_MISSING else Priority.MEDIUM
    else:
        quote = req.evidence[0].quote if req.evidence else req.title
        text = f'What exactly do you mean by "{quote}"?'
        priority = Priority.MEDIUM
    return ClarificationQuestion(text=text, priority=priority, category=req.category, about=req.title)


def build_questions(requirements: list[Requirement]) -> list[ClarificationQuestion]:
    questions = [_question_for(r) for r in requirements if r.classification is not Classification.CONFIRMED]
    return sorted(questions, key=lambda q: PRIORITY_ORDER[q.priority])
