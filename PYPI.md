# MAGI-2.5 Beta for Python

[BeatAPI overview](https://beatapi.io/magi-2-5-api) · [Beta API contract](https://beatapi.io/docs/api-reference/video-api/magi-2-5-beta) · [Current pricing](https://api.beatapi.io/v1/pricing)

Preview an eight-second video request locally with Python 3.10+ and `beatapi-magi-2-5` 0.2.0. This example needs no key and makes no network requests.

```python
from beatapi_magi_2_5 import plan

prompt = "Follow a paper boat under a stone arch in the rain."
draft = plan(prompt, 8)
assert draft["dryRun"]
assert draft["request"]["generate_audio"] is True
print(draft["request"]["model"], draft["request"]["duration"])
```

The example prints `magi-2.5-beta 8`. Omit the duration for five seconds. Choose 4–30 whole seconds at 1080p with synchronized sound. The default aspect ratio is `16:9`. For portrait video, pass `aspect_ratio="9:16"`.

For reference footage, supply lists of public HTTPS URLs in `reference_images` (up to 10), `reference_videos` (up to 5) or `reference_audios` (up to 5). Refer to them by position in your prompt with `@image1`, `@video1` and `@audio1`. Each video or audio clip must last 2–30 seconds, with a 30-second total per kind. Check rights, media format, duration and accessibility separately. Planning validates the request structure without fetching files or checking service availability.

## Moving from 0.1.0

Replace `compare` with `plan` and read `draft["request"]`. The old MAGI-2 baseline approval cannot authorize a Beta job. Start with a new preview and a new decision about cost. No video was generated to test this package.

## Approve one paid video

On 2026-12-29 the published Beta rate was USD 1.20 per video for all supported durations. Check the current price and obtain explicit approval for this exact request. Without approval, stop at the local draft.

Only after approval, import `generate` and `poll` from `beatapi_magi_2_5`. Call `generate` once with the same shot inputs and the options `confirm_beta_paid=True, api_key=key, request_id=uid, wait=False`. Load the key server-side and save a fresh UUID string as `uid` for this job. Keep the key, inputs, IDs and results private.

Save `t = result["task"]` from the returned result. For a pending task, use `result = poll(t["id"], api_key=key, initial_delay=t["delay"])` to read that job. On success, read `result["task"]["urls"]`. The SDK polls without registering callbacks or downloading the video.

The SDK never retries a submission automatically. Calling it twice can send two requests. After a timeout, an uncertain response or HTTP 409, check task history first. An idempotent replay requires the same key, path and byte-identical body within 24 hours of a successful request. Polling follows the server interval, defaulting to eight seconds when omitted. It stops after 60 reads or ten minutes, with a 20-second limit per request. A local timeout does not cancel the remote job.
