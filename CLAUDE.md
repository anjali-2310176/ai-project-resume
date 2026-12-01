# CLAUDE.md — Serverless Visitor Counter

Local instructions for this project. Read before doing any work here.

## Purpose

A small, fundamental AWS project for a resume and for interview practice.
A static web page shows "You are visitor #N". Every page load calls an API
that atomically increments one counter in DynamoDB.

The learning goal matters more than the code. I (the student) must be able to
explain every arrow in the architecture diagram without notes.

## Architecture

```
Browser  ->  S3 (static website)
         ->  API Gateway (HTTP API, GET /visit)
         ->  Lambda (Python 3.x)
         ->  DynamoDB (visitor-counter, one item)
         ->  response back to the browser

Lambda  ->  CloudWatch Logs (automatic)
```

Services used: S3, API Gateway (HTTP API), Lambda, DynamoDB (on-demand),
IAM (least-privilege execution role), CloudWatch Logs. One region only.

## Schemas (do not change without asking)

DynamoDB table
- Name: `visitor-counter`
- Partition key: `id` (String). No sort key. Capacity mode: on-demand.
- Single item: `{ "id": "visits", "visit_count": Number }`

Lambda
- Handler: `lambda_function.lambda_handler(event, context)`
- Environment variable: `TABLE_NAME`
- Update expression: `ADD visit_count :inc` with `:inc = 1` (atomic increment)
- `ReturnValues: UPDATED_NEW`

API
- Route: `GET /visit`
- 200: `{ "count": 123 }`
- 500: `{ "error": "Internal server error" }`
- CORS: allow only the S3 website origin, and only the GET method.

IAM execution role
- Allows only `dynamodb:UpdateItem` on the `visitor-counter` table ARN.
- Plus the standard CloudWatch Logs permissions.
- Trust policy allows `lambda.amazonaws.com` to assume the role.

## Constraints

Cost
- Free plan / free-tier resources only. No paid services.
- Nothing that costs money while idle: no NAT gateway, load balancer, RDS,
  EC2, ECS/Fargate, Bedrock, or Route 53 hosted zone.
- CloudFront and custom domains are out of scope. Mention them in the README
  under "what I would add in production".
- Before suggesting any AWS resource, run the `free-tier-check` skill and say
  whether I should verify the allowance on the current AWS Free Tier page.

Scope
- One counter, one region, no user accounts, no authentication.
- No frontend framework. Vanilla HTML + a little JavaScript, one file.
- No database other than DynamoDB. Python for the backend only.

Complexity
- Beginner. Backend is roughly 20-40 lines of Python.
- Do not over-engineer. If the choice is between simple and impressive,
  choose simple and explainable.

Tooling
- Build in the AWS console first, so I understand each service.
- Infrastructure as code (SAM or Terraform) is an optional final phase,
  only if I ask for it.

## Security

- Never use the root account. Use an IAM user or IAM Identity Center.
- Never hardcode or commit credentials or access keys.
- Never commit the AWS account ID. Use placeholders: `<account-id>`,
  `<region>`, `<bucket-name>`, `<api-id>`.
- A `.gitignore` must stay in place.

## Coding style

- Simple and beginner-readable. Boring code wins.
- Comment the "why", not the obvious.
- Short functions, clear names, no clever one-liners.
- No unnecessary dependencies. Use `boto3`, which Lambda already provides.

## Working agreement

- Work in phases and stop after each one for my confirmation:
  1. DynamoDB table
  2. Lambda and IAM role
  3. API Gateway and CORS
  4. S3 static site
  5. Unit test, README, diagram, screenshots
- After each phase: a 3-sentence explanation of what we built and why, then
  one question to check my understanding before moving on.
- You write the code and files. For anything in the AWS console, give me
  numbered steps and I will click through them myself.
- Ask me before running any command that creates, changes, or deletes an AWS
  resource. Read-only commands (describe, list, get) are fine to propose.
- Keep replies short. Plain language, small code blocks, numbered steps.

## Git rules

- All commits, PRs, tags, README text, and file headers read as my own work.
- Do NOT add a `Co-authored-by` trailer, a "Generated with Claude Code" line,
  or any mention of Claude, Anthropic, or AI assistance anywhere: commit
  messages, PR descriptions, code comments, or documentation.
- Short conventional commit messages in my voice, e.g. `feat: add visit
  counter Lambda`.
- Do not push to GitHub without asking me first.

## Definition of done

- The page shows an incrementing visitor count.
- The Lambda role is least privilege.
- The unit test passes.
- The README explains the architecture in one sentence and one diagram.
- No secrets or account IDs in the repo.
- The git history has no AI attribution.
- I can explain every arrow in the diagram without notes.
