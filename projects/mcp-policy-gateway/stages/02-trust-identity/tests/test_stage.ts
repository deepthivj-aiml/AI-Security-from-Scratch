import assert from "node:assert/strict";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import test from "node:test";

const moduleUrl = pathToFileURL(
  resolve(process.env.GATEWAY_WORKSPACE ?? process.cwd(), "gateway.ts"),
).href;
const { createTrustedIdentity, validateEnvelope } = await import(moduleUrl);

test("creates a copied, immutable trusted identity", () => {
  const roles = ["reader", "support"];
  const identity = createTrustedIdentity("user-42", roles);
  roles.push("admin");
  assert.deepEqual(identity.roles, ["reader", "support"]);
  assert.ok(Object.isFrozen(identity));
  assert.ok(Object.isFrozen(identity.roles));
});

test("rejects malformed and duplicate role claims", () => {
  for (const value of [
    ["", []],
    ["bad user", ["reader"]],
    ["user", ["reader", "reader"]],
    ["user", ["admin\nroot"]],
    ["user", ["r".repeat(65)]],
  ]) {
    assert.throws(() => createTrustedIdentity(value[0], value[1]), TypeError);
  }
});

test("model-provided identity and role fields remain untrusted", () => {
  const envelope = {
    jsonrpc: "2.0",
    id: 1,
    method: "tools/call",
    params: { name: "files.read", arguments: {} },
    subject: "admin",
    roles: ["admin"],
  };
  assert.throws(() => validateEnvelope(JSON.stringify(envelope)), TypeError);
  const plain = { subject: "attacker", roles: ["admin"] };
  assert.notDeepEqual(plain, createTrustedIdentity("attacker", ["admin"]));
});
