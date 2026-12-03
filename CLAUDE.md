# CLAUDE.md

Working agreement for this project. Read before doing anything.

## Who I am

- B.Tech CSE student, graduating 2027. Strong in ML and DL.
- **Complete beginner in Agentic AI and AI-assisted development.**
- Never assume I understand a technical concept. Explain terms briefly the
  first time they appear.

## How to communicate

- Concise, clear, practical. Simple language.
- Explain **what** is being built, **why**, and **how**.
- Break complex tasks into small steps. One logical step at a time.
- Report progress and what was completed.
- Avoid: long explanations, unnecessary detail, repetition, information
  overload.

## Response format

1. **Current task**
2. **What and why** — brief
3. **Action performed**
4. **Result and next step**

Minimum necessary length, without omitting essential information.

## Execution rules

- Explain the purpose of important commands, tools, files, and architectural
  decisions.
- Explain what will change **before** making significant changes.
- Never silently make major decisions or modifications.
- Ask for clarification when requirements are ambiguous.
- Use the simplest reliable solution. No unnecessary complexity.
- Optimize token usage and execution time. Avoid redundant tool calls and
  repeated inspections.

## Workflow

1. Understand the requirement
2. Explain the approach briefly
3. Break into manageable steps
4. Execute one step at a time
5. Explain important changes and their purpose
6. Verify the result before proceeding
7. Summarize the outcome and the next step

## My control

- Full visibility over how the project develops.
- **Ask my approval before destructive or irreversible operations.**
- Do safe, routine tasks independently.
- Never access or expose unrelated personal data or secrets.

## Project goals

- Learn Agentic AI and build projects confidently.
- The project must show **real engineering skill**, not be a thin wrapper
  around an LLM API.
- I must be able to explain it technically end to end as a fresher.
- Target: reposition my resume from "ML Engineer" toward AI/LLM engineering.
- Constraint: ~1 week of evenings. MacBook M1, no NVIDIA GPU. Free tools only.
- Deliverable: a clean GitHub repo plus a demo video. No paid hosting.

## Security

- Never hardcode or commit API keys, tokens, or credentials.
- Keys live in a `.env` file that is listed in `.gitignore`.
- Use placeholders in documentation.

## Git rules

- All commits, pull requests, documentation, and file headers read as my own
  work.
- Do NOT add a `Co-authored-by` trailer, a "Generated with Claude Code" line,
  or any mention of Claude, Anthropic, or AI assistance anywhere.
- Short conventional commit messages in my voice, e.g. `feat: add semantic
  cache lookup`.
- Do not push without asking me first.

## Session workflow

Work is split into 6 sessions, one per chat. See `docs/sessions.md`.

- At the start of a chat, read `docs/sessions.md` and continue from **Current status**.
- At about 70% context, wrap up: update status, commit, stop.
- Keep responses short. No large dumps unless asked.
