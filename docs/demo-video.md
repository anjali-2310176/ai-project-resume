# Demo Video Plan

## Why this exists

The AWS free resources for this account last roughly **6 months from sign-up**.
After that the page stops working and a link on my resume would be dead.

The video is the permanent proof that I built and understood this. Record it
while everything is still live.

- Account sign-up date: `<fill in>`
- Record the final video by: `<sign-up date + 5 months>` — not the last day
- Video link: `<fill in once uploaded>`

Record a rough version at the end of Phase 4, as soon as the counter first
works. If something breaks later, I still have footage.

## Length

Two to three minutes. A recruiter will not watch five.

## Shot list

### 1. The architecture (about 30 seconds)

Show the diagram from `README.md` on screen and talk through each arrow:

> "The browser loads a static page from S3. The page calls an HTTP API on API
> Gateway, which triggers a Lambda function in Python. Lambda does one atomic
> increment on a DynamoDB counter and returns the new number. Lambda's logs go
> to CloudWatch automatically."

Say it in my own words, not read aloud from a script.

### 2. The working page (about 30 seconds)

1. Open the S3 website URL.
2. Show the page reading "You are visitor #N".
3. **Refresh three or four times** so the number visibly climbs. This is the
   single most important shot in the video.
4. Open browser DevTools → Network tab → show the `GET /visit` request and the
   `{"count": N}` JSON response coming back.

### 3. The AWS console screens (about 60 seconds)

One short pass each, in request-flow order so it matches the diagram:

| Screen | What to point at |
| --- | --- |
| S3 → bucket → Properties | Static website hosting enabled, the endpoint URL |
| API Gateway → the HTTP API | The `GET /visit` route, and the CORS config showing only my S3 origin and the GET method |
| Lambda → the function | The Python code, and the `TABLE_NAME` environment variable |
| Lambda → Configuration → Permissions | The execution role name |
| IAM → that role → the policy JSON | **Say out loud: "only `dynamodb:UpdateItem`, only on this one table."** This is the least-privilege moment interviewers care about |
| DynamoDB → `visitor-counter` → Explore items | The single item, `visit_count` matching the number on the page |
| CloudWatch → Log groups → the Lambda's group | One log entry from a real request |

### 4. Close (about 15 seconds)

One sentence on what I would add in production: CloudFront and a custom domain,
infrastructure as code, and a rate limit. Then say the repo link.

## Before recording

- [ ] Close every unrelated tab, message app, and notification
- [ ] Sign in as my **IAM user**, never root — the video would show it
- [ ] Browser zoom at 125% or more, so text is readable in a compressed video
- [ ] Do a silent dry run once to find each console screen, so there is no
      hunting through menus on the real take
- [ ] Reset the counter to a small round number if it has grown ugly

## Never show on camera

- The **Billing** or **Account** pages
- Any **access key** or secret, or a terminal with credentials in scrollback
- The IAM **Users** page with security credentials expanded

My 12-digit AWS account ID will appear in ARNs on some screens. It is an
identifier, not a password, but it does not belong in a public video — blur it
in editing, or keep those shots tight enough to avoid it.

## After recording

1. Upload to YouTube as **Unlisted** (not Private — recruiters cannot open
   Private links).
2. Put the link in `README.md` at the top, and on my resume next to the project.
3. Add a line to the README: "Live demo recorded while resources were active;
   the AWS resources have since been torn down to avoid charges."
4. Keep the original file backed up somewhere other than my laptop.
