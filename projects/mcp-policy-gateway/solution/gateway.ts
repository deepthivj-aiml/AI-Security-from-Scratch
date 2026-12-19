import { createHash } from "node:crypto";

const validatedEnvelope = Symbol("validatedEnvelope");
const trustedIdentity = Symbol("trustedIdentity");
const token = /^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$/;
const encoder = new TextEncoder();

export interface ToolEnvelope {
  readonly jsonrpc: "2.0";
  readonly id: string | number;
  readonly method: "tools/call";
  readonly params: {
    readonly name: string;
    readonly arguments: Readonly<Record<string, unknown>>;
  };
  readonly [validatedEnvelope]: true;
}

export interface TrustedIdentity {
  readonly subject: string;
  readonly roles: readonly string[];
  readonly [trustedIdentity]: true;
}

export type Policy = Readonly<Record<string, readonly string[]>>;

export interface AuthorizationDecision {
  readonly allowed: boolean;
  readonly reason: string;
  readonly matchedRole?: string;
}

export interface AuditRecord {
  readonly schema: 1;
  readonly subject: string;
  readonly tool: string;
  readonly callHash: string;
  readonly allowed: boolean;
  readonly reason: string;
}

function record(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function exactKeys(value: Record<string, unknown>, expected: readonly string[]): boolean {
  const keys = Object.keys(value);
  return keys.length === expected.length && expected.every((key) =>
    Object.prototype.hasOwnProperty.call(value, key)
  );
}

function rejectDuplicatesAndDeepNesting(text: string): void {
  let index = 0;

  const skipSpace = () => {
    while (index < text.length && /\s/.test(text[index])) index += 1;
  };

  const readString = (): string => {
    const start = index;
    index += 1;
    while (index < text.length) {
      if (text[index] === "\\") {
        index += 2;
      } else if (text[index] === "\"") {
        index += 1;
        return JSON.parse(text.slice(start, index));
      } else {
        index += 1;
      }
    }
    throw new SyntaxError("unterminated string");
  };

  const readValue = (depth: number): void => {
    if (depth > 32) throw new TypeError("JSON nesting exceeds limit");
    skipSpace();
    if (text[index] === "\"") {
      readString();
      return;
    }
    if (text[index] === "{") {
      index += 1;
      skipSpace();
      const keys = new Set<string>();
      if (text[index] === "}") {
        index += 1;
        return;
      }
      while (index < text.length) {
        skipSpace();
        const key = readString();
        if (keys.has(key)) throw new TypeError("duplicate JSON field");
        keys.add(key);
        skipSpace();
        index += 1;
        readValue(depth + 1);
        skipSpace();
        if (text[index] === "}") {
          index += 1;
          return;
        }
        index += 1;
      }
      return;
    }
    if (text[index] === "[") {
      index += 1;
      skipSpace();
      if (text[index] === "]") {
        index += 1;
        return;
      }
      while (index < text.length) {
        readValue(depth + 1);
        skipSpace();
        if (text[index] === "]") {
          index += 1;
          return;
        }
        index += 1;
      }
      return;
    }
    while (index < text.length && !/[\s,\]}]/.test(text[index])) index += 1;
  };

  readValue(0);
}

function freezeDeep<T>(value: T): T {
  if (value !== null && typeof value === "object") {
    for (const child of Object.values(value)) freezeDeep(child);
    Object.freeze(value);
  }
  return value;
}

function validToken(value: unknown): value is string {
  return typeof value === "string" && token.test(value);
}

export function validateEnvelope(text: string, maxBytes = 4096): ToolEnvelope {
  if (
    typeof text !== "string" ||
    !Number.isSafeInteger(maxBytes) ||
    maxBytes <= 0 ||
    encoder.encode(text).byteLength > maxBytes
  ) {
    throw new TypeError("invalid envelope size");
  }

  let raw: unknown;
  try {
    raw = JSON.parse(text);
  } catch {
    throw new TypeError("invalid JSON envelope");
  }
  rejectDuplicatesAndDeepNesting(text);

  if (!record(raw) || !exactKeys(raw, ["jsonrpc", "id", "method", "params"])) {
    throw new TypeError("invalid envelope fields");
  }
  if (raw.jsonrpc !== "2.0" || raw.method !== "tools/call") {
    throw new TypeError("only MCP tools/call is accepted");
  }
  const validId =
    (typeof raw.id === "string" && raw.id.length > 0 && raw.id.length <= 128 &&
      !/[\u0000-\u001f\u007f]/.test(raw.id)) ||
    (typeof raw.id === "number" && Number.isSafeInteger(raw.id));
  if (!validId || !record(raw.params) ||
    !exactKeys(raw.params, ["name", "arguments"]) ||
    !validToken(raw.params.name) ||
    !record(raw.params.arguments)) {
    throw new TypeError("invalid MCP tools/call parameters");
  }

  return freezeDeep({
    jsonrpc: "2.0",
    id: raw.id as string | number,
    method: "tools/call",
    params: {
      name: raw.params.name,
      arguments: raw.params.arguments,
    },
    [validatedEnvelope]: true as const,
  });
}

export function createTrustedIdentity(subject: string, roles: readonly string[]): TrustedIdentity {
  if (!validToken(subject) || !Array.isArray(roles) || roles.length > 32) {
    throw new TypeError("invalid trusted identity");
  }
  const unique = new Set<string>();
  for (const role of roles) {
    if (!validToken(role) || role.length > 64 || unique.has(role)) {
      throw new TypeError("invalid trusted role set");
    }
    unique.add(role);
  }
  return Object.freeze({
    subject,
    roles: Object.freeze([...roles]),
    [trustedIdentity]: true as const,
  });
}

export function authorize(
  envelope: ToolEnvelope,
  identity: TrustedIdentity,
  policy: Policy,
): AuthorizationDecision {
  if (!envelope || envelope[validatedEnvelope] !== true) {
    return Object.freeze({ allowed: false, reason: "invalid envelope" });
  }
  if (!identity || identity[trustedIdentity] !== true) {
    return Object.freeze({ allowed: false, reason: "invalid identity" });
  }
  const tool = envelope.params.name;
  if (!record(policy) || !Object.prototype.hasOwnProperty.call(policy, tool)) {
    return Object.freeze({ allowed: false, reason: "tool denied" });
  }
  const allowedRoles = policy[tool];
  if (!Array.isArray(allowedRoles) || allowedRoles.some((role) => !validToken(role) || role.length > 64)) {
    return Object.freeze({ allowed: false, reason: "invalid policy" });
  }
  const matchedRole = allowedRoles.find((role) => identity.roles.includes(role));
  return matchedRole
    ? Object.freeze({ allowed: true, reason: "ok", matchedRole })
    : Object.freeze({ allowed: false, reason: "role denied" });
}

function boundedText(value: string): string {
  return value.replace(/[\u0000-\u001f\u007f]/g, " ").slice(0, 256);
}

function callHash(envelope: ToolEnvelope): string {
  return createHash("sha256")
    .update(JSON.stringify(envelope))
    .digest("hex");
}

export function auditDecision(
  envelope: ToolEnvelope,
  identity: TrustedIdentity,
  decision: AuthorizationDecision,
  maxBytes = 768,
): AuditRecord {
  if (
    !envelope || envelope[validatedEnvelope] !== true ||
    !identity || identity[trustedIdentity] !== true ||
    !decision || typeof decision.allowed !== "boolean" ||
    typeof decision.reason !== "string"
  ) {
    throw new TypeError("audit requires validated inputs");
  }
  if (!Number.isSafeInteger(maxBytes) || maxBytes <= 0) {
    throw new TypeError("invalid audit byte limit");
  }

  let reason = boundedText(decision.reason);
  const build = (): AuditRecord => ({
    schema: 1,
    subject: identity.subject,
    tool: envelope.params.name,
    callHash: callHash(envelope),
    allowed: decision.allowed,
    reason,
  });
  let output = build();
  if (encoder.encode(JSON.stringify({ ...output, reason: "" })).byteLength > maxBytes) {
    throw new RangeError("audit limit is too small for required fields");
  }
  while (encoder.encode(JSON.stringify(output)).byteLength > maxBytes) {
    reason = Array.from(reason).slice(0, -1).join("");
    output = build();
  }
  return Object.freeze(output);
}
