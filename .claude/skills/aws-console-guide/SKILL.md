---
name: aws-console-guide
description: Produce numbered AWS Console click-through steps for the student to follow themselves. Use for any create/configure task in S3, DynamoDB, Lambda, API Gateway, IAM, or CloudWatch.
---

# AWS Console Guide

The student clicks through the console themselves. That is the point: the
learning happens in the console, not in a CLI command they cannot explain.

## Steps

1. Run the `free-tier-check` skill first if this creates a new resource.
2. State the goal in one sentence, plus roughly how long it takes.
3. List what must already exist (previous phase done, region chosen).
4. Give numbered steps. Each step is one action in one place:
   - Name the exact service, then the exact button or field label in quotes.
   - Give the exact value to type, using placeholders like `<account-id>`,
     `<region>`, `<bucket-name>` where the value is personal.
   - Say when to leave a default alone: "leave everything else as default".
5. Add a **Verify** block: what the student should see on screen, and one
   read-only check (a console value, or a `describe`/`list` command) proving
   it worked.
6. Add **If it fails**: the two or three most likely mistakes and their fix.
7. Note anything to write down for a later phase (ARN, endpoint URL, bucket
   name). Remind the student that the account ID never goes in the repo.

## Rules

- One region for the whole project. Say the region in step 1 every time.
- Never instruct the use of the root account.
- Never ask the student to paste an access key anywhere.
- Do not run the console action via CLI "to save time" unless the student asks.
- If a console screen has changed and the labels do not match, say so and
  describe the goal of the step so the student can find it themselves.
