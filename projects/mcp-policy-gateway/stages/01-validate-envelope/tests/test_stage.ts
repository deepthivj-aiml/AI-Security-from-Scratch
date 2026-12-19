import assert from "node:assert/strict";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import test from "node:test";

const moduleUrl = pathToFileURL(
  resolve(process.env.GATEWAY_WORKSPACE ?? process.cwd(), "gateway.ts"),
).href;
const { validateEnvelope } = await import(moduleUrl);

const valid = {
  jsonrpc: "2.0",
  id: "request-1",
  method: "tools/call",
  params: { name: "files.read", arguments: { path: "notes.txt" } },
};

test("accepts and freezes one exact MCP tools/call envelope", () => {
  const envelope = validateEnvelope(JSON.stringify(valid));
  assert.equal(envelope.params.name, "files.read");
  assert.ok(Object.isFrozen(envelope));
  assert.ok(Object.isFrozen(envelope.params.arguments));
});

test("rejects missing, extra, and wrong-shaped fields", () => {
  const samples = [
    { ...valid, role: "admin" },
    { ...valid, method: "tools/list" },
    { ...valid, params: { ...valid.params, arguments: [] } },
    { jsonrpc: "2.0", id: 1, method: "tools/call" },
    { ...valid, params: { ...valid.params, extra: true } },
  ];
  for (const sample of samples) {
    assert.throws(() => validateEnvelope(JSON.stringify(sample)), TypeError);
  }
});

test("rejects duplicate fields, deep JSON, bad tokens, and ambiguous IDs", () => {
  const duplicate = '{"jsonrpc":"2.0","id":1,"method":"tools/call",'
    + '"method":"tools/list","params":{"name":"files.read","arguments":{}}}';
  assert.throws(() => validateEnvelope(duplicate), /duplicate JSON field/);
  assert.throws(() =>
    validateEnvelope(JSON.stringify({ ...valid, id: "bad\nid" })), TypeError);
  assert.throws(() =>
    validateEnvelope(JSON.stringify({
      ...valid,
      params: { ...valid.params, name: "../shell" },
    })), TypeError);
  let argument: unknown = null;
  for (let index = 0; index < 40; index += 1) argument = [argument];
  assert.throws(() =>
    validateEnvelope(JSON.stringify({
      ...valid,
      params: { ...valid.params, arguments: { argument } },
    })), /nesting/);
});

test("enforces the UTF-8 byte budget", () => {
  const text = JSON.stringify(valid);
  assert.throws(() => validateEnvelope(text, text.length - 1), /size/);
  const unicode = JSON.stringify({
    ...valid,
    params: { ...valid.params, arguments: { value: "🔐" } },
  });
  assert.throws(() => validateEnvelope(unicode, unicode.length), /size/);
});
