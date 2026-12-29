# MAGI-2.5 Beta | Python and TypeScript SDK

[BeatAPI overview](https://beatapi.io/magi-2-5-api) · **[Beta API docs](https://beatapi.io/docs/api-reference/video-api/magi-2-5-beta)** | Earlier coverage · [GitBook](https://beatapi.gitbook.io/beatapi/model-guides/magi-2-5-api-guide) · [Spotify EP18](https://open.spotify.com/episode/4Ocvc2pnZ9D3D5NZxC58st) · [Zenodo preprint](https://zenodo.org/records/25748790)

Plan a shot locally with version 0.2.0. Check the model and duration before spending credits. **Keep payment approval off until you review the request and its cost.**

![MAGI-2.5 API for Python and TypeScript](cover.png)

## Preview a request without a key

Use a trusted 0.2.0 checkout with Python 3.10+ or Node.js 22.14+. Registry publication is pending. With the 0.2.0 SDK installed, both examples print `magi-2.5-beta` and `8`. Neither sends a request.

```python
from beatapi_magi_2_5 import plan

prompt = "Follow a paper boat under a stone arch in the rain."
draft = plan(prompt, 8)
assert draft["dryRun"]
print(draft["request"]["model"], draft["request"]["duration"])
```

```ts
import { plan } from "@beatapi/magi-2-5-api";
const input = { prompt: "Follow a paper boat under a stone arch in the rain.", duration: 8 };
const draft = plan(input);
console.log(draft.request.model, draft.request.duration);
```

From a trusted source checkout, install into a virtual environment with `python -m pip install .` and run `python examples/demo.py`. For TypeScript, run `npm ci --ignore-scripts`, `npm run build` and `node dist/examples/demo.js`. These demos use the five-second default. Dependency installation can require network access.

Choose 4–30 whole seconds. For portrait video, set `aspect_ratio` to `9:16`. The SDK requests 1080p with audio. Optional `reference_images`, `reference_videos` and `reference_audios` take arrays of public HTTPS links (up to 10, 5 and 5 respectively). The preview checks structure locally. Check media access and duration separately against the Beta docs.

## Migrate from 0.1.0

Replace `compare` and the MAGI-2 baseline with a fresh Beta plan. Read `request.model` instead of `target.verifyBeforeMigration`. Old approvals and task IDs do not carry over. The preview cannot verify service availability or output quality.

## Approve one paid video

Review the exact preview and [current price](https://api.beatapi.io/v1/pricing) with the person paying. Use these functions on a trusted server. Calling them without approval returns a local draft. Pass approval only for the reviewed inputs and cost, a server-side key and a fresh UUID string for this job. Keep the UUID privately before submitting.

Supply a function that saves the returned task ID privately before polling. Use an async callback in TypeScript and a synchronous callback in Python. Call the submission function once. It returns the final video URLs after success. A queued or processing response needs status reads, while an immediate success needs none.

### TypeScript

```ts
import { generate, plan, poll, type Input } from "@beatapi/magi-2-5-api";

export async function submitVideo(
  input: Input,
  key: string,
  uid: string,
  saveTaskId: (id: string) => Promise<void>,
  approved = false,
) {
  if (approved !== true) return plan(input);
  const result = await generate(input, {
    confirmBetaPaid: true, apiKey: key, requestId: uid, wait: false,
  });
  if (result.dryRun) return result;
  const t = result.task;
  await saveTaskId(t.id);
  const done = t.status === "succeeded"
    ? t
    : (await poll(t.id, key, t.delay)).task;
  return done.urls;
}
```

### Python

```python
from beatapi_magi_2_5 import generate, plan, poll

def submit_video(prompt, duration, key, uid, save_task_id, *, approved=False, **inputs):
    if approved is not True:
        return plan(prompt, duration, **inputs)
    result = generate(
        prompt, duration, **inputs,
        confirm_beta_paid=True, api_key=key, request_id=uid, wait=False
    )
    if result["dryRun"]:
        return result
    t = result["task"]
    save_task_id(t["id"])
    if t["status"] in ("queued", "processing"):
        result = poll(t["id"], api_key=key, initial_delay=t["delay"])
    return result["task"]["urls"]
```

The SDK has no cross-call lock. Let errors stop the operation. If saving the ID or checking status fails, recover the existing job through task history or use `poll` with its known ID. The SDK does not download the video.

After HTTP 409, an interrupted submission or a timeout, check task history before taking any further action. Never resubmit automatically. Polling stops after 60 reads or ten minutes, with a 20-second limit per request. A local timeout does not cancel a remote job. Keep keys, prompts, IDs and output links private. No paid generation was tested for this guide.

[Self-hosting cost study · replication files (v2026.12.1)](https://github.com/BeatAPI/open-weight-video-api-economics-benchmark/releases/tag/v2026.12.1) · [BeatAPI gallery](https://beatapi.io/magi-2-5-prompts)
