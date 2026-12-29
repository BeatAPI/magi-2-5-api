const fs = require("node:fs");
fs.mkdirSync("dist/beatapi_magi_2_5", { recursive: true });
for (const path of ["client.cjs", "beatapi_magi_2_5/model.json"])
  fs.copyFileSync(path, "dist/" + path);
