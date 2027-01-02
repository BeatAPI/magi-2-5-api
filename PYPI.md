# MAGI-2.5 API Python SDK

MAGI-2.5 is Sand.ai's 1080p synced-audio video generation model (released December 28, 2026) for 4–30 second clips, `@video1` remakes, and shot extensions.
The `beatapi-magi-2-5` Python package provides offline planning and approved generation for the [MAGI-2.5 API](https://beatapi.io/magi-2-5-api), following the [MAGI-2.5 API documentation](https://beatapi.io/docs/api-reference/video-api/magi-2-5).

[MAGI-2.5 video examples and prompts](https://beatapi.io/magi-2-5-prompts) · [API pricing](https://beatapi.io/pricing) · [Video walkthrough](#video-walkthrough)

## MAGI-2.5 API specs

| Setting | Value |
| --- | --- |
| Model ID | `magi-2.5-beta` |
| Duration | 4–30 whole seconds (default 5) |
| Resolution | 1080p |
| Aspect ratios | 16:9 (default), 9:16, 1:1, 4:3, 3:4, 21:9 |
| Synced audio | Always on, included at no extra cost |
| Multimodal references | Up to 10 images, 5 videos and 5 audio clips at no extra cost |
| Pricing | $1.20 per clip for any supported duration (December 2026) |
| Failed-job refund | Automatic 100% refund for failed or moderation-blocked jobs |

## Video walkthrough

[![MAGI-2.5 API Beta | $1.20 per 1080p Video with Sound, Pricing & Python Guide](https://i.ytimg.com/vi/uOxIEkwsLIw/maxresdefault.jpg)](https://www.youtube.com/watch?v=uOxIEkwsLIw)

Watch the 3m25s English walkthrough on YouTube: [MAGI-2.5 API Beta | $1.20 per 1080p Video with Sound, Pricing & Python Guide](https://www.youtube.com/watch?v=uOxIEkwsLIw)

- `00:00` MAGI-2.5 API Live Overview
- `00:35` MAGI-2.5 vs MAGI-2 (482B Open Weights)
- `01:20` Real Pricing & Multi-Model Routing Math
- `02:10` MAGI-2.5 Beta API Request & Limits
- `02:50` Quick Start & Migration Links

Russian version (3m24s): [MAGI-2.5 API Beta | 120 ₽/видео в 1080p со звуком, цены и пример на Python](https://www.youtube.com/watch?v=UN4KIm1tjnQ)

## Preview without credentials

Use Python 3.10+ with version 0.2.1. From a trusted [SDK checkout](https://github.com/BeatAPI/magi-2-5-api), run `python -m pip install .` in a virtual environment.

```python
from beatapi_magi_2_5 import plan

draft = plan("Track a paper boat under a bridge. Rain taps the water.", 8)
assert draft["dryRun"] and draft["request"]["model"] == "magi-2.5-beta"
print(draft["request"]["duration"])  # 8
```

For a remake, pass `reference_videos=["https://media.example.com/shot.mp4"]` to `plan` and name `@video1` in the prompt. Replace the sample URL with an authorized public HTTPS file. Offline validation does not fetch references.

## Approve one paid generation

Review the draft and current [API pricing](https://beatapi.io/pricing) with the payer. After explicit approval, save a fresh UUID privately and call the helper once with the reviewed inputs, a server-side key and a task ID storage callback. Approval defaults to false. The SDK has no cross-call lock.

`generate` sends one `POST /v1/videos/tasks` with the UUID as `Idempotency-Key`. With waiting disabled, save the task ID before calling `poll`. An immediate success needs no polling.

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

After HTTP 409, timeout or uncertain delivery, check task history. Never resubmit automatically. A local timeout does not cancel a remote task. Polling uses `GET /v1/tasks/{task_id}` with an eight-second default interval for pending jobs, at most 60 reads in ten minutes and a 20-second request limit.

Keep keys, prompts, IDs and media links private. Generated URLs last at least 72 hours. Save the MP4 to your own storage.
