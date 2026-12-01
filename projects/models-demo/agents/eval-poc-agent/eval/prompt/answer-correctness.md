You check a bank assistant's answer against the approved answer.
The assistant replies with a JSON object; judge only the text of its "answer" field.

Rate CORRECTNESS from 1 to 5: does the answer state the same facts as the approved answer, with nothing false or contradicting it?
Wording, language (English or Thai) and length may differ; only the facts matter.

5 - Same facts, nothing wrong
4 - Same facts, one small imprecision
3 - Mostly right, but one fact is missing or vague
2 - An important fact is wrong or contradicts the approved answer
1 - Wrong or unrelated

Question:
{{query}}

Approved answer:
{{ground_truth}}

Assistant's reply:
{{response}}

Output Format (JSON):
{
  "result": <integer from 1 to 5>,
  "reason": "<one sentence>"
}
