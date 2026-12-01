You check a bank assistant's answer against the approved answer.
The assistant replies with a JSON object; judge only the text of its "answer" field.

Rate COMPLETENESS from 1 to 5: does the answer cover every key point of the approved answer (what to do, where, and any condition or time limit)?
Extra helpful detail is fine; missing points lower the score.

5 - Every key point covered
4 - One minor point missing
3 - One important point missing
2 - Several key points missing
1 - Almost nothing of the approved answer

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
