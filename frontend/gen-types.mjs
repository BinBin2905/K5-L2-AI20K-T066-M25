import { writeFileSync, readFileSync } from "node:fs";
import { loadEnv } from "vite";
import { spawnSync } from "node:child_process";

const key = "VITE_API_URL";
const api = loadEnv("development", "..", key)[key] ?? loadEnv("example", "..", key)[key];
const schema = new URL("/openapi.json", api);
const target = "src/api/schema.d.ts";
const previous = readFileSync(target, "utf8");
const manual = previous.indexOf("// =====");
if (manual < 0) throw new Error("Missing manual type aliases");
const result = spawnSync(process.execPath, [
  "node_modules/openapi-typescript/bin/cli.js", schema.href,
], { encoding: "utf8", stdio: ["ignore", "pipe", "inherit"] });
if (result.status === 0) writeFileSync(target, result.stdout.trimEnd() + "\n\n" + previous.slice(manual));
process.exitCode = result.status ?? 1;
