# DESIGN.md Output Specification

Reference for the structural contract the generated `DESIGN.md` must satisfy. Read this when
writing or repairing the YAML front matter, when section order or heading names are in question, or
when `npx @google/design.md lint DESIGN.md` reports a structural error.

Normative source: <https://github.com/google-labs-code/design.md/blob/main/docs/spec.md>

## Valid top-level YAML keys

Only these keys are allowed in the front matter:

`version`, `name`, `description`, `colors`, `typography`, `rounded`, `spacing`, `components`.

Any other top-level key is a spec violation.

## YAML front matter structure

```yaml
---
version: alpha
name: Brand Name
description: Optional one-line description
colors:
  token-name: "#HEX"
typography:
  token-name:
    fontFamily: Font Name
    fontSize: Npx
    fontWeight: N
    lineHeight: N
    letterSpacing: Npx
    fontFeature: "cv01, tnum"       # optional
    fontVariation: "..."            # optional
rounded:
  scale-level: Npx
spacing:
  scale-level: Npx
components:
  component-name:
    property: value or "{ref}"
---
```

Color values are hex strings. Typography entries are objects with complete properties. Component
properties that reference tokens use the `{colors.primary}` / `{rounded.sm}` / `{typography.label-lg}`
syntax rather than literal hex or px values.

## Section order (must follow)

1. `## Overview` (alias: Brand & Style)
2. `## Colors`
3. `## Typography`
4. `## Layout` (alias: Layout & Spacing)
5. `## Elevation & Depth` (alias: Elevation)
6. `## Shapes`
7. `## Components`
8. `## Do's and Don'ts`

## Component property tokens (spec-defined)

- `backgroundColor`: Color
- `textColor`: Color
- `typography`: Typography reference
- `rounded`: Dimension
- `padding`: Dimension
- `size`: Dimension
- `height`: Dimension
- `width`: Dimension

## Heading rules

- **Duplicate `##` headings are an error.** Two `## Colors` sections invalidate the document; reject
  and fix before output.
- **Unknown section headings are preserved** as-is, not rejected. Do not delete a heading the source
  site or the spec introduces.

A filled example that passes the spec is in `examples/design-md-template.md`.
