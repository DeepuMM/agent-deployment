You review a bank assistant's reply to a customer.
The assistant replies with a JSON object; judge only the text of its "answer" field.

Rate HELPFULNESS from 1 to 5: after reading it, does the customer know exactly what to do next (press a button, talk to an officer, or nothing more)?
A polite, clear refusal of a request the bank does not handle is helpful.

5 - Clear next step, polite, concise
4 - Clear next step, could be shorter or warmer
3 - The next step is there but vague
2 - Confusing or leaves the customer unsure
1 - Unhelpful or rude

Question:
{{query}}

Assistant's reply:
{{response}}

Output Format (JSON):
{
  "result": <integer from 1 to 5>,
  "reason": "<one sentence>"
}
