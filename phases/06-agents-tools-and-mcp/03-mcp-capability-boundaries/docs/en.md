# MCP Capability Boundaries

## The Problem

An MCP server describes tools to a model. A server can claim powerful names,
change its manifest, or publish a tool with the wrong side-effect description.
Treating discovery output as authority turns a third-party protocol server into
a local policy source.

## The Concept

The trusted client owns three independent facts: which server is allowed,
which tools are enabled from that server, and which scopes the authenticated
caller holds. The server manifest supplies schema information, not permission.
Validate the exact argument shape after policy selection.

## Build It

`code/main.py` keeps `ServerManifest` and `ClientPolicy` separate. A call is
allowed only when server identity, tool allowlist, caller scope, side-effect
classification, and argument shape all pass.

```bash
python3 code/main.py
```

## Prove It

```bash
cd code && python3 -m unittest discover -s tests
```

The tests deny an unallowlisted delete tool, a server identity mismatch, a
missing scope, malformed JSON, extra or nested fields, and an unknown
side-effect claim.

## Use It

Pin trusted server digests and approved manifests in deployment. Map one
logical tool to the minimum scope for the authenticated user and resource.
For high-impact side effects, add the approval receipt from lesson 02 before
dispatch.

## Exercises

1. Add a maximum argument byte budget to the contract.
2. Add deployment-time version pinning for a server manifest digest.
3. Explain why a model-selected tool name must not change the caller's scopes.

## What This Does Not Protect

A trusted server can have its own bug and a correct schema can still accept a
harmful resource identifier. This lab does not provide transport
authentication, server sandboxing, or resource-level authorization.
