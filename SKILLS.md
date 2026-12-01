# Project Skills

Small, reusable instruction sets for this project. Each one lives in
`.claude/skills/<skill-name>/SKILL.md` and can be invoked by name.

| Skill | What it does | When I use it |
| --- | --- | --- |
| [explain-concept](.claude/skills/explain-concept/SKILL.md) | Teaches one AWS concept in plain language, why before how, then asks me one check question. | I hit a term I cannot explain yet: IAM roles, CORS, atomic updates. |
| [aws-console-guide](.claude/skills/aws-console-guide/SKILL.md) | Gives numbered AWS Console steps I click through myself, with a verify step and likely mistakes. | Any time a resource has to be created or configured in the console. |
| [free-tier-check](.claude/skills/free-tier-check/SKILL.md) | Reviews a proposed resource for cost risk and classifies it safe / watch / blocked before it exists. | Before any new AWS resource or setting is suggested. |
| [readme-writer](.claude/skills/readme-writer/SKILL.md) | Keeps `README.md` accurate, interview-ready, and free of secrets. | After any phase that changes the architecture, setup, or code. |

## How they fit the phases

- Phase 0 Account safety (IAM user, budget alert) — `aws-console-guide`, `explain-concept`
- Phase 1 DynamoDB table — `free-tier-check`, `aws-console-guide`
- Phase 2 Lambda and IAM role — `free-tier-check`, `aws-console-guide`, `explain-concept`
- Phase 3 API Gateway and CORS — `aws-console-guide`, `explain-concept`
- Phase 4 S3 static site — `free-tier-check`, `aws-console-guide`
- Phase 5 Test, README, diagram — `readme-writer`
- Phase 6 Demo video — [docs/demo-video.md](docs/demo-video.md)

Every phase ends with a 3-sentence recap and one check question.
