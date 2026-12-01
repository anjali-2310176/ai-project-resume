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
4. Give numbered steps. **One small action per step**, never bundled:
   - Name the exact service, then the exact sidebar item, tab, and button or
     field label, in quotes. Do not assume the student can find it.
   - Give the exact value to type, using placeholders like `<account-id>`,
     `<region>`, `<bucket-name>` where the value is personal.
   - Say what should appear on screen after the step, so the student knows it
     worked before moving on.
   - Say when to leave a default alone: "leave everything else as default".
   - Explain any AWS term the first time it appears, in one short line.
5. Flag risky steps with a literal **RISKY STEP** label. For each one: what
   could go wrong in plain language, a note to go slowly and read the screen
   before clicking, and a check to confirm it was done right. Always risky:
   the root account, access keys, making an S3 bucket or object public,
   writing or editing IAM permissions, creating anything that could cost
   money, leaving the free plan, and deleting any resource.
6. Add a **Verify** block: what the student should see on screen, and one
   read-only check (a console value, or a `describe`/`list` command) proving
   it worked.
7. Add **If it fails**: the two or three most likely mistakes and their fix.
8. Note anything to write down for a later phase (ARN, endpoint URL, bucket
   name). Remind the student that the account ID never goes in the repo.

## Rules

- One region for the whole project. Say the region in step 1 every time.
- Never instruct the use of the root account.
- Never ask the student to paste an access key anywhere.
- Do not run the console action via CLI "to save time" unless the student asks.
- If a console screen has changed and the labels do not match, say so and
  describe the goal of the step so the student can find it themselves.
- From Phase 3 onward, end with a reminder to capture a screen recording of
  the finished screen for `docs/demo-video.md`. The AWS resources expire in
  roughly 6 months; the video is the lasting proof.
