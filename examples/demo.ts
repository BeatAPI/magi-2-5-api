import { plan } from "../client.cjs";
const report = plan({
  prompt: "Track a paper boat through a stone arch in soft rain.",
});
console.log(JSON.stringify(report, null, 2));
