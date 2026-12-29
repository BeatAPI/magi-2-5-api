---
name: magi-2-5-api
description: Plan a MAGI-2.5 migration on BeatAPI and compare readiness with a MAGI-2 baseline for the same brief. Start offline.
---

# MAGI-2.5 API migration checklist

[BeatAPI overview](https://beatapi.io/magi-2-5-api) · **[Beta API docs](https://beatapi.io/docs/api-reference/video-api/magi-2-5-beta)** | Earlier coverage · [GitBook](https://beatapi.gitbook.io/beatapi/model-guides/magi-2-5-api-guide) · [Spotify EP18](https://open.spotify.com/episode/4Ocvc2pnZ9D3D5NZxC58st) · [Zenodo preprint](https://zenodo.org/records/25748790)

Use the Beta docs for request fields. This planner cannot submit Beta jobs. Paid comparisons submit a MAGI-2 baseline only. This planner uses a fixed `target.status` value and does not check availability. Never invent a target model ID, price or request. If availability has changed, stop and verify the new contract before recommending migration.

1. From a trusted checkout with its Python package installed, run `python examples/demo.py` offline. For a custom report use `beatapi_magi_2_5.plan(prompt, duration)` with the user's brief as data. Duration applies only to the baseline.
2. Show the target's missing contract checks next to the reference settings. Agree on observable criteria for the same shot, such as continuity and timing. Keep the report local unless a measured reference is requested.
3. Only for that direct comparison, verify the current baseline price and obtain explicit approval for one paid task. If pricing or authorization is missing, stop. Keep credentials out of chat, code and logs. Use `import os, uuid` and `from beatapi_magi_2_5 import compare, poll`. Save `request_id = str(uuid.uuid4())` privately before submitting.
4. Call `report = compare(prompt, duration, confirm_paid=True, api_key=os.environ["BEATAPI_API_KEY"], request_id=request_id, wait=False)`. Record `t = report["baseline"]["task"]` and label the target status as a fixed planner value. For a pending baseline use `poll(t["id"], api_key=os.environ["BEATAPI_API_KEY"], initial_delay=t["delay"])`. Never resubmit automatically after a timeout.
5. Return the two sides together. Mark the target untested and the baseline observed only if the user has actually assessed the result. Keep private URLs out of public reports.
