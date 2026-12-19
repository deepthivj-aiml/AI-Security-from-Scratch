const validatedEnvelope = Symbol("validatedEnvelope");
const trustedIdentity = Symbol("trustedIdentity");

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

export function validateEnvelope(text: string, maxBytes = 4096): ToolEnvelope {
  throw new Error("Stage 1: implement strict MCP envelope validation");
}

export function createTrustedIdentity(subject: string, roles: readonly string[]): TrustedIdentity {
  throw new Error("Stage 2: implement trusted identity creation");
}

export function authorize(
  envelope: ToolEnvelope,
  identity: TrustedIdentity,
  policy: Policy,
): AuthorizationDecision {
  throw new Error("Stage 3: implement exact role authorization");
}

export function auditDecision(
  envelope: ToolEnvelope,
  identity: TrustedIdentity,
  decision: AuthorizationDecision,
  maxBytes = 768,
): AuditRecord {
  throw new Error("Stage 4: implement bounded audit output");
}
