# DESIGN.md Writing Guidelines

Reference for the quality rules that apply while composing the document. Read this before writing
the section prose and the `## Do's and Don'ts` list, or when reviewing a draft that reads like a
token dump.

## Do

- **Follow the spec exactly.** Valid YAML front matter (hex color values, typography objects with
  complete properties) and correct section order. Every generated file must pass
  `npx @google/design.md lint`.
- **Use token references in components.** Component properties such as `backgroundColor` must use
  `{colors.primary}` syntax, not hardcoded hex values.
- **Document every observed component state.** Hover, focus, active, selected, pressed each map to a
  separate component entry, for example `button-primary` and `button-primary-hover`.
- **Capture full CSS for shadows.** Write `0 4px 6px rgba(0,0,0,0.1)`, not "subtle shadow".
  Downstream consumers need parseable `box-shadow` values.
- **Verify colors against screenshots.** CSS inspection can miss overlay effects and gradient
  blends; cross-check against visual evidence.
- **Provide open-source font substitutes.** Proprietary fonts need documented alternatives (Inter,
  DM Sans, etc.).
- **Write brand voice as design critique.** The Overview section should read like a designer
  describing visual personality, not a feature list.
- **Name tokens by role** (primary, secondary, surface, ink) not by appearance — unless the
  descriptive name is the brand's own convention.

## Don't

- **Don't invent placeholder values.** If a token category is missing, skip it. Fabricated values
  break the design system.
- **Don't mix tokens from multiple themes.** If a site has light and dark modes, ask the user which
  to document. Never blend both into one DESIGN.md.
- **Don't use generic Do's/Don'ts.** Every rule must reference a specific token or property. "Use
  good contrast" is useless; "Reserve `{colors.tertiary}` for primary actions only" is actionable.
- **Don't omit lineHeight or letterSpacing.** Typography tokens without these are incomplete per the
  spec.
- **Don't flatten layered shadows.** Multiple box-shadow layers must be preserved as-is with commas.
- **Don't skip the Overview.** It is the design rationale that guides future decisions. Without it,
  the document is just a token dump.
- **Don't use duplicate section headings.** The spec errors on duplicate `##` headings (for example
  two `## Colors` sections).
- **Don't use unknown YAML keys at the top level.** Only `version`, `name`, `description`, `colors`,
  `typography`, `rounded`, `spacing`, and `components` are valid in front matter.

## Section prose order

Write each `##` section in spec order:

1. **Overview** — 3-8 sentence design critique: dominant surface, typeface personality, accent
   colour behaviour, depth approach, signature element.
2. **Colors** — describe each palette's role, referencing the YAML token names.
3. **Typography** — describe font personalities, pairings, and size roles.
4. **Layout** — grid system, max-width, spacing philosophy, responsive behaviour.
5. **Elevation & Depth** — shadow system, surface levels, or alternative hierarchy methods.
6. **Shapes** — border radius philosophy, corner treatment per element type.
7. **Components** — each component's role and styling rules.
8. **Do's and Don'ts** — 5-8 each, every rule referencing a specific token.
