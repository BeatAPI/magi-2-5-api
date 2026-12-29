import json
from beatapi_magi_2_5 import plan

report = plan("Track a paper boat through a stone arch in soft rain.")
print(json.dumps(report, indent=2))
