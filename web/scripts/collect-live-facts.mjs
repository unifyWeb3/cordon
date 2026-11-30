/**
 * Read-only dump of the live facts quoted in a run transcript.
 *
 *   cd web && node scripts/collect-live-facts.mjs <caseId> [<caseId> ...]
 *
 * Prints only public chain state. It never signs, writes or broadcasts anything, and it reads
 * no private key -- the account below is a zero key, which the SDK needs only to satisfy the
 * client shape.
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
if (!cases.length) cases.push("live-missing-tx-fix-final");

console.log("contract", ADDRESS);
console.log();

const stats = await client.readContract({ address: ADDRESS, functionName: "stats", args: [] });
console.log("stats", JSON.stringify(stats));
console.log();

const all = await client.readContract({ address: ADDRESS, functionName: "list_cases", args: [] });
console.log("list_cases", JSON.stringify(all));
console.log();

for (const c of cases) {
  const read = async (fn) => {
    try {
      return await client.readContract({ address: ADDRESS, functionName: fn, args: [c] });
    } catch (e) {
      return `THREW: ${String(e).slice(0, 120)}`;
    }
  };
  console.log("=== case", c);
  console.log("  verdict        ", await read("get_verdict"));
  console.log("  is_frozen      ", await read("is_frozen"));
  console.log("  seconds_left   ", await read("seconds_remaining"));
  const ev = await read("get_evidence");
  if (typeof ev === "string") {
    console.log("  get_evidence   ", ev);
  } else {
    console.log("  evidence       ", JSON.stringify(ev.evidence));
    console.log("  rationale      ", JSON.stringify(ev.rationale));
    console.log("  target_binding ", ev.target_binding);
    console.log("  evidence_verif ", ev.evidence_verified);
    console.log("  frozen         ", ev.frozen);
    console.log("  expires_at     ", JSON.stringify(ev.expires_at));
    console.log("  leader_verdict ", ev.leader_verdict);
    console.log("  validator_agred", ev.validator_agreed);
    console.log("  submitted_at   ", ev.submitted_at);
  }
  const bundle = await read("verdict_bundle");
  console.log("  bundle         ", JSON.stringify(bundle));
  console.log();
}
