---
name: readme-writer
description: Write or update README.md so it stays accurate and interview-ready. Use after any phase that changes the architecture, setup steps, or code.
---

# README Writer

The README is the part a recruiter or interviewer actually reads. It must match
what was really built, and the student must be able to defend every line.

## Required sections, in order

1. **Title and one-sentence explanation** — what it does, in one sentence a
   non-engineer understands.
2. **Architecture diagram** — one ASCII diagram showing every hop:
   Browser -> S3 -> API Gateway -> Lambda -> DynamoDB -> back to the browser,
   with CloudWatch Logs off the Lambda.
3. **How it works** — the request flow in numbered steps, one line each.
4. **Services used** — a short table: service, why it is here.
5. **Setup** — numbered steps to rebuild it from nothing, in phase order,
   using placeholders for anything personal.
6. **Repo layout** — the file tree with a one-line purpose per file.
7. **Testing** — the command to run the unit test and what it mocks.
8. **Cost** — why this stays inside the free tier, and the idle cost.
9. **What I would add in production** — CloudFront and a custom domain,
   infrastructure as code, caching, a WAF or rate limit, CI, alarms. One line
   each, with the reason.

## Steps

1. Read the current code and IAM files before editing. The README describes
   what exists, never what was planned.
2. Update only the sections the latest change touched. Do not rewrite the file.
3. Check every claim against a real file or resource name.
4. Scan for leaked `<account-id>`, real bucket names, real API endpoints, and
   access keys. Replace with placeholders.
5. Confirm the git rule: no mention of Claude, Anthropic, or AI assistance
   anywhere in the file. The voice is first person, the student's own.

## Rules

- Plain language. Expand an acronym the first time it appears.
- Keep it under roughly two screens. Detail belongs in `docs/architecture.md`.
- Every section must help the student answer an interview question. If a
  section does not, cut it.
