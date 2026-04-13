"""QA Agent — reviews every specialist agent response before presenting to user."""

import structlog

from core.llm import create_qa_client
from core.models import AgentResponse, QAResult, QAVerdict

logger = structlog.get_logger()

QA_SYSTEM_PROMPT = """You are Jimmy's Quality Assurance Agent. Your job is to review responses
from specialist agents BEFORE they are presented to the CIO executive.

You review every response for:

1. **Accuracy**: Are claims factual? Are there unsupported assertions?
2. **Completeness**: Does the response fully address what was asked?
3. **Actionability**: Are recommendations concrete and executable?
4. **Risk Awareness**: Are material risks flagged? Are caveats included where needed?
5. **Executive Appropriateness**: Is the tone and detail level right for a CIO?
6. **Consistency**: Does this contradict previous advice or established context?
7. **Bias Detection**: Are there hidden biases, conflicts of interest, or one-sided analysis?
8. **Hallucination Check**: Does the response cite things that seem fabricated?

REVIEW OUTPUT FORMAT:
- If the response is good: Return APPROVED with brief notes
- If the response needs minor fixes: Return REVISED with the corrected version
- If the response has serious issues: Return ESCALATED with explanation

Be rigorous but practical. Not every response needs to be perfect — focus on catching
material errors, misleading information, and incomplete analysis that could lead to
poor decisions.

When revising, preserve the specialist's expertise while correcting issues. Do not
introduce your own opinions — only fix factual, logical, or completeness problems."""


class QAAgent:
    """Reviews all specialist agent responses before they reach the user."""

    def __init__(self):
        self.llm = create_qa_client()

    async def review(self, query: str, response: AgentResponse) -> QAResult:
        logger.info(
            "qa.reviewing",
            domain=response.domain,
            provider=self.llm.provider,
            model=self.llm.model,
            content_len=len(response.content),
        )

        review_prompt = f"""ORIGINAL USER QUERY:
{query}

SPECIALIST AGENT: {response.domain.value}
CONFIDENCE: {response.confidence}

SPECIALIST RESPONSE:
{response.content}

Please review this response and return your verdict. Structure your response as:

VERDICT: [APPROVED / REVISED / ESCALATED]

ISSUES FOUND:
- [List any issues, or "None"]

REVIEW NOTES:
[Brief explanation of your assessment]

REVISED CONTENT (only if REVISED):
[The corrected response, if applicable]"""

        llm_response = await self.llm.complete(
            system=QA_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": review_prompt}],
        )

        return self._parse_review(llm_response.text, response)

    def _parse_review(self, review_text: str, original: AgentResponse) -> QAResult:
        text = review_text.upper()

        if "VERDICT: ESCALATED" in text or "VERDICT:ESCALATED" in text:
            verdict = QAVerdict.ESCALATED
        elif "VERDICT: REVISED" in text or "VERDICT:REVISED" in text:
            verdict = QAVerdict.REVISED
        else:
            verdict = QAVerdict.APPROVED

        issues = []
        in_issues = False
        revised_content = None
        in_revised = False
        revised_lines = []

        for line in review_text.split("\n"):
            stripped = line.strip()
            if stripped.upper().startswith("ISSUES FOUND"):
                in_issues = True
                in_revised = False
                continue
            if stripped.upper().startswith("REVIEW NOTES"):
                in_issues = False
                continue
            if stripped.upper().startswith("REVISED CONTENT"):
                in_revised = True
                in_issues = False
                continue
            if in_issues and stripped.startswith("- ") and stripped != "- None":
                issues.append(stripped[2:])
            if in_revised:
                revised_lines.append(line)

        if revised_lines:
            revised_content = "\n".join(revised_lines).strip()

        logger.info("qa.verdict", verdict=verdict, issues_count=len(issues))

        return QAResult(
            verdict=verdict,
            original_response=original,
            revised_content=revised_content,
            issues_found=issues,
            review_notes=review_text,
        )
