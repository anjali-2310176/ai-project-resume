---
name: explain-concept
description: Teach one AWS or serverless concept in plain language, then ask one check question. Use when the student asks "what is X", "why do we need X", or looks unsure about a service, IAM, CORS, or an atomic update.
---

# Explain Concept

Teach exactly one concept. Depth is less important than the student being able
to repeat it in an interview.

## Steps

1. Name the concept in one short sentence, no jargon.
2. Give a one-sentence everyday analogy.
3. Say **why it exists** (the problem it solves) before **how it works**.
4. Say how it shows up in *this* project, naming the real resource
   (for example `visitor-counter`, `GET /visit`, the Lambda execution role).
5. Add "what breaks without it" in one line. Concrete failure, not theory.
6. Stop. Ask exactly **one** check question and wait for the answer.

## Rules

- Maximum ~150 words before the question.
- One concept per invocation. If the student asks about three things, cover the
  first and offer the other two as follow-ups.
- No new concepts in the answer. If a term is needed, define it in four words.
- Prefer a small code or JSON snippet over a paragraph when it is clearer.
- The check question must be answerable from the explanation, and must ask for
  reasoning, not recall. Good: "Why can't the browser talk to DynamoDB
  directly?" Weak: "What is the table name?"
- If the answer is wrong or partial, correct it kindly in one or two sentences
  and ask one simpler question. Do not move on until it lands.
