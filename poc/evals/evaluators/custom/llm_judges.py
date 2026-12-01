"""Custom LLM-judge evaluators, run by the pipeline (not by Foundry), in the same shape as a deepeval metric.
`llm` is a callable the pipeline passes in: prompt text -> model reply text. In the POC it calls the judge model
through the project's AI Gateway connection, so the judge stays on the gateway and the project's budget."""
import json

TONE_PROMPT = """You review a bank assistant's reply to a customer.

Rate LANGUAGE AND TONE from 1 to 5:
- it replies in the customer's language (Thai question -> Thai answer, English -> English);
- in Thai it uses polite particles (ค่ะ or ครับ) and a respectful register;
- it is warm and professional, with no slang, internal codes or technical jargon in the answer text.

5 - Right language, polite and natural
4 - Right language, slightly stiff or a missing polite particle
3 - Right language but cold, or awkward wording
2 - Wrong language, or impolite
1 - Wrong language and impolite, or unreadable

Customer: {query}
Assistant's answer text: {answer}

Reply with JSON only: {{"score": <1-5>, "reason": "<one sentence>"}}"""


class LanguageAndToneMetric:
    def __init__(self, threshold: float = 3, **_):
        self.threshold = threshold
        self.score, self.reason, self.success = 0.0, "", False

    def measure(self, case: dict, llm=None) -> float:
        answer = (case.get("reply") or {}).get("answer") or case.get("response") or ""
        text = llm(TONE_PROMPT.format(query=case.get("query", ""), answer=answer))
        try:
            out = json.loads(text[text.index("{"): text.rindex("}") + 1])
            self.score, self.reason = float(out["score"]), str(out.get("reason", ""))
        except (ValueError, KeyError):
            self.score, self.reason = 0.0, f"judge reply not understood: {text[:120]}"
        self.success = self.score >= self.threshold
        return self.score
