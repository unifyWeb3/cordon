/**
 * One-line-per-case verdict dump. Cheaper than collect-live-facts.mjs: two reads per case,
 * which keeps it inside the public endpoint's 30-requests-per-minute budget.
 *
 *   cd web && node scripts/live-verdict-table.mjs [caseId ...]
 */

import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { createClient } from "genlayer-js";
import { studionet } from "genlayer-js/chains";

const HERE = dirname(fileURLToPath(import.meta.url));
const WEB = resolve(HERE, "..");

function loadEnv() {
  const out = {};
  const raw = readFileSync(resolve(WEB, ".env.local"), "utf8");
  for (const line of raw.split("\n")) {
    const t = line.trim();
    if (!t || t.startsWith("#")) continue;
    const i = t.indexOf("=");
    if (i > 0) out[t.slice(0, i).trim()] = t.slice(i + 1).trim();
  }
  return out;
}

const env = loadEnv();
const client = createClient({ chain: studionet, account: "0x" + "0".repeat(40) });
const ADDRESS = env.NEXT_PUBLIC_HALT_ADDRESS;

const cases = process.argv.slice(2);
if (!cases.length) {
  const all = await client.readContract({ address: ADDRESS, functionName: "list_cases", args: [] });
  cases.push(...all);
}

for (const c of cases) {
  try {
    const v = await client.readContract({ address: ADDRESS, functionName: "get_verdict", args: [c] });
    const f = await client.readContract({ address: ADDRESS, functionName: "is_frozen", args: [c] });
    console.log(`${c}\t${v}\tfrozen=${f}`);
  } catch (e) {
    console.log(`${c}\tERROR\t${String(e).split("\n")[0]}`);
  }
}
