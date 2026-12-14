import json
from datasentinel_core.tools import profile_table

print(json.dumps(profile_table("orders"), indent=2, default=str))