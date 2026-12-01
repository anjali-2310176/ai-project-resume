---
name: free-tier-check
description: Check a proposed AWS resource for cost risk before it is created. Run this before suggesting any new AWS resource or setting.
---

# Free Tier Check

Run **before** the resource exists, not after the bill arrives. The rule for
this project: nothing that costs money while idle.

## Steps

1. Name the resource and the exact setting that drives its cost
   (capacity mode, instance size, storage class, request count).
2. Classify it:
   - **Safe** — free tier, or pay-per-request and effectively zero at this
     project's traffic (a few hundred requests).
   - **Watch** — free up to a limit the student could pass by accident.
     Say the limit and what passing it costs.
   - **Blocked** — costs money while idle, or is out of scope for this project.
     Refuse and give the free alternative.
3. State idle cost explicitly: "costs nothing when nobody visits the page", or
   "charges per hour whether used or not".
4. Say which free-tier allowance applies and tell the student to verify the
   current number on the AWS Free Tier page, because the allowances change and
   some are 12-month-only rather than always-free.
5. Give the cheapest safe configuration for what the student actually wants.
6. For **Watch** and **Blocked**, name the teardown or guardrail: what to
   delete afterwards, or the Billing budget alert to set.

## Known rulings for this project

- **Safe**: DynamoDB on-demand (one tiny item), Lambda (always-free monthly
  request and compute allowance), API Gateway HTTP API (free-tier requests,
  then per-million), S3 static hosting (a few small files), CloudWatch Logs
  (small volume; set log retention rather than "Never expire"), IAM (free).
- **Blocked**: NAT gateway, load balancer, RDS, EC2, ECS/Fargate, Bedrock,
  Route 53 hosted zone, CloudFront and custom domains (out of scope — they go
  in the README under "what I would add in production").

## Rules

- Do not quote a dollar figure as if it were current. Give the shape of the
  charge ("per hour, always on") and point at the pricing page.
- Blocked means blocked, even if it would look impressive on the resume.
- Always recommend a Billing budget alert at a few dollars as a safety net.
