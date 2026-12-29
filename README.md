# MAGI-2.5 API migration | Python and TypeScript SDK

[BeatAPI overview](https://beatapi.io/magi-2-5-api) · **[Beta API docs](https://beatapi.io/docs/api-reference/video-api/magi-2-5-beta)** | Earlier coverage · [GitBook](https://beatapi.gitbook.io/beatapi/model-guides/magi-2-5-api-guide) · [Spotify EP18](https://open.spotify.com/episode/4Ocvc2pnZ9D3D5NZxC58st) · [Zenodo preprint](https://zenodo.org/records/25748790)

Use the SDK’s offline checklist to compare your workflow with the Beta docs. **This tool cannot submit MAGI-2.5 Beta jobs.** Approve a paid comparison only if you want a MAGI-2 baseline.

![MAGI-2.5 migration checklist for Python and TypeScript SDK](cover.png)

## Inspect a migration plan offline

From a source checkout, use a Python 3.10+ virtual environment or Node.js 22.14+. Both demos print a comparison without credentials. Neither demo submits a job.

```sh
python -m pip install .
python examples/demo.py
```

```sh
npm ci --ignore-scripts
npm run build
node dist/examples/demo.js
```

## Compare from an installed package

```python
from beatapi_magi_2_5 import plan

report = plan("Track a paper boat through a stone arch in soft rain.")
assert report["target"]["verifyBeforeMigration"]
assert report["dryRun"]
```

```ts
import { plan } from "@beatapi/magi-2-5-api";
const report = plan({ prompt: "Track a paper boat through a stone arch in soft rain." });
console.log(report.target.verifyBeforeMigration);
```

Use `compare` for the same report with an optional paid baseline. Only after approving the cost, pass `confirm_paid=True, api_key=key, request_id=uuid` in Python or a second options object `{confirmPaid: true, apiKey: key, requestId: uuid}` in TypeScript. Keep the request UUID and brief privately. Set `wait=False` or `wait: false` to persist the task ID immediately.

When the baseline is pending, read `t` from `baseline.task` and resume the comparison with `poll(t["id"], api_key=key, initial_delay=t["delay"])` or `await poll(t.id, key, t.delay)`. This returns the readiness checklist and updated task without the original brief. The two SDKs share the baseline configuration in `beatapi_magi_2_5/model.json`.

## Read the migration report

Use the same shot brief to decide what you can carry forward. For a paper boat passing under an arch, record whether it stays in frame and whether the rain sound matches the scene. Keep those observations with your brief for a future comparison. No MAGI-2.5 output has been measured here.

| Check on 2026-12-29 | MAGI-2.5 target | MAGI-2 baseline |
| --- | --- | --- |
| Role in this planner | Migration checklist | Optional paid comparison |
| Request | Verify the current request fields before migration | This planner uses text, 4–30 whole seconds, 16:9, 1080p and synchronized audio |
| Price | Check current pricing for the selected version | $0.64 for eight seconds at the listed rate |
| Result | No submission, task or video | Optional paid task with a private URL on success |

The planner uses a fixed `target.status` value. It does not check service availability. Use `target.verifyBeforeMigration` as a checklist. Only `baseline.request` contains a request body. For a paid comparison, `baseline.task` contains the task state instead. Never assume the target will accept the same fields. Recheck the official contract and pricing before using either side.

[Self-hosting cost study · replication files (v2026.12.1)](https://github.com/BeatAPI/open-weight-video-api-economics-benchmark/releases/tag/v2026.12.1) · [BeatAPI gallery](https://beatapi.io/magi-2-5-prompts)

## Avoid duplicate charges

A paid comparison submits one baseline request. Use a fresh UUID for each separately approved job. Within 24 hours, the same idempotency key and byte-identical request can replay a successful response. On an interrupted submission or HTTP 409, check task history before doing anything else. On HTTP 401 check the credential, on 402 check the balance, and on 429 wait before checking again.

Polling follows the server delay, with an eight-second fallback, up to 60 reads or ten minutes. Each request has a 20-second limit. Failure or an unexpected response stops the client. A local timeout does not cancel a submitted job. Protect the brief, task ID, key and output URL. The client never downloads the video.
