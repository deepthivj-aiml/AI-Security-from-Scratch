import assert from "node:assert/strict";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import test from "node:test";

const moduleUrl = pathToFileURL(
  resolve(process.env.GATEWAY_WORKSPACE ?? process.cwd(), "gateway.ts"),
).href;
const { authorize, createTrustedIdentity, validateEnvelope } = await import(moduleUrl);

const envelope = validateEnvelope(JSON.stringify({
  jsonrpc: "2.0",
  id: 7,
  method: "tools/call",
  params: { name: "files.read", arguments: { path: "notes.txt" } },
}));

test("allows an exact tool and trusted role", () => {
  const identity = createTrustedIdentity("alice", ["reader"]);
  assert.deepEqual(
    authorize(envelope, identity, { "files.read": ["reader"] }),
    { allowed: true, reason: "ok", matchedRole: "reader" },
  );
});

test("denies unknown tools, missing roles, and policy wildcards", () => {
  const identity = createTrustedIdentity("alice", ["reader"]);
  const samples = [
    {},
    { "*": ["reader"] },
    { "files.*": ["reader"] },
    { "files.read": ["admin"] },
  ];
  for (const policy of samples) {
    assert.equal(authorize(envelope, identity, policy).allowed, false);
  }
});

test("rejects plain identities and inherited or malformed policy", () => {
  const plainIdentity = { subject: "alice", roles: ["reader"] };
  assert.equal(
    authorize(envelope, plainIdentity, { "files.read": ["reader"] }).allowed,
    false,
  );
  const inherited = Object.create({ "files.read": ["reader"] });
  assert.equal(
    authorize(envelope, createTrustedIdentity("alice", ["reader"]), inherited).allowed,
    false,
  );
  assert.equal(
    authorize(
      envelope,
      createTrustedIdentity("alice", ["reader"]),
      { "files.read": ["reader", 42] },
    ).allowed,
    false,
  );
});
