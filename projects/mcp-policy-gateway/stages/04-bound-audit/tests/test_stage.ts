import assert from "node:assert/strict";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import test from "node:test";

const moduleUrl = pathToFileURL(
  resolve(process.env.GATEWAY_WORKSPACE ?? process.cwd(), "gateway.ts"),
).href;
const {
  auditDecision,
  authorize,
  createTrustedIdentity,
  validateEnvelope,
} = await import(moduleUrl);

function fixture(secret = "customer-secret") {
  const envelope = validateEnvelope(JSON.stringify({
    jsonrpc: "2.0",
    id: "sensitive-request-id",
    method: "tools/call",
    params: { name: "billing.refund", arguments: { secret, amount: 10 } },
  }));
  const identity = createTrustedIdentity("user-42", ["finance"]);
  const decision = authorize(envelope, identity, { "billing.refund": ["finance"] });
  return { envelope, identity, decision };
}

test("audits a decision without arguments, request ID, or roles", () => {
  const { envelope, identity, decision } = fixture();
  const row = auditDecision(envelope, identity, decision);
  const encoded = JSON.stringify(row);
  assert.deepEqual(
    Object.keys(row),
    ["schema", "subject", "tool", "callHash", "allowed", "reason"],
  );
  assert.match(row.callHash, /^[a-f0-9]{64}$/);
  assert.doesNotMatch(encoded, /customer-secret|sensitive-request-id|finance/);
});

test("hashes exact call input and preserves a boolean decision", () => {
  const first = fixture();
  const second = fixture("other-secret");
  assert.notEqual(
    auditDecision(first.envelope, first.identity, first.decision).callHash,
    auditDecision(second.envelope, second.identity, second.decision).callHash,
  );
  const denied = authorize(
    first.envelope,
    first.identity,
    { "billing.refund": ["admin"] },
  );
  assert.equal(auditDecision(first.envelope, first.identity, denied).allowed, false);
});

test("bounds Unicode output by bytes and refuses impossible limits", () => {
  const { envelope, identity, decision } = fixture();
  const noisy = {
    ...decision,
    reason: "denied 🔐 " .repeat(200) + "\nforged-line",
  };
  const row = auditDecision(envelope, identity, noisy, 280);
  assert.ok(new TextEncoder().encode(JSON.stringify(row)).byteLength <= 280);
  assert.doesNotMatch(row.reason, /[\u0000-\u001f\u007f]/);
  assert.throws(() => auditDecision(envelope, identity, decision, 100), RangeError);
});
