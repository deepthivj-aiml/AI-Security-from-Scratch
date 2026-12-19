# Output Encoding Across Sinks

## The Problem

Even a correct model answer can become an injection when an application puts
it into the wrong sink. The same `"; ...` string can become an HTML event
handler, SQL syntax, a shell command, or a path. One global “sanitizer” cannot
handle all of them.

## The Concept

The trusted application knows the sink. Preserve model output as data by
using the sink's structured API:

| Sink | Correct boundary |
| --- | --- |
| HTML | Contextual escaping for text or attributes |
| URL | Percent-encode one path segment |
| SQL | Parameter placeholder plus a separate values tuple |
| Shell/process | Argv list with `shell=False`; do not build a shell string |
| JSON contract | Parse and validate the exact field set and types |

## Build It

`code/main.py` implements each boundary for a small synthetic application.
It demonstrates an HTML payload, a SQL injection string, and shell
metacharacters without executing them. The command representation is an
allowlisted argv tuple.

```bash
python3 code/main.py
```

## Prove It

```bash
cd code && python3 -m unittest discover -s tests
```

The tests show that an HTML payload cannot create markup, a URL value remains
one segment, SQL input stays separate from the query, a shell-shaped string
stays one argv element, and malformed structured output fails closed.

## Use It

Production templating systems provide context-aware HTML escaping. Database
drivers provide parameter binding. Process libraries accept argument arrays.
Schema validators produce typed objects before downstream use. Choose the API
that matches the exact sink instead of chaining ad-hoc replace functions.

## Exercises

1. Add a Markdown renderer and define which HTML tags, links, and protocols are allowed.
2. Add a command result for an argument with quotes and spaces; verify it remains one argument.
3. Explain why URL encoding and HTML escaping cannot replace each other.

## What This Does Not Protect

Encoding prevents output from changing syntax; it does not make harmful text
benign. The model could write a convincing phishing message that is perfectly
escaped. SQL parameterization does not grant row-level authorization, and an
argv list does not make an allowed program safe if it receives a dangerous
semantic argument.
