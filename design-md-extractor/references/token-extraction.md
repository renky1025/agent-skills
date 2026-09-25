# Token Extraction Playbook

Reference for turning observed CSS and screenshots into DESIGN.md tokens. Read this during token
extraction, when a token category is ambiguous or missing, or when the source site is a SPA,
uses compressed CSS, or ships multiple themes.

## Colors

Identify 4-8 core colors. At minimum: primary, secondary, tertiary, neutral, surface. Prefer the
Recommended Token Names from the spec. Verify colors against screenshots: CSS inspection can miss
overlay effects and gradient blends.

Name tokens by role (primary, secondary, surface, ink) rather than by appearance — unless the
descriptive name is the brand's own convention.

## Typography

Extract every distinct type style and map it to a semantic name: h1, h2, h3, body-lg, body-md,
body-sm, label-lg, label-md, label-sm, caption. Record `fontFamily`, `fontSize`, `fontWeight`,
`lineHeight`, and `letterSpacing` for each.

- Typography tokens without `lineHeight` or `letterSpacing` are incomplete per the spec.
- Check `font-feature-settings` for OpenType features: `cv01-99`, `ss01-20`, `tnum`, `dlig`, etc.
- Include `fontFeature` and `fontVariation` when they are observable in the source site's
  `@font-face` rules or computed styles. Both are part of the Typography token spec.
- Provide open-source font substitutes for proprietary fonts (Inter, DM Sans, and similar).

## Spacing

Detect the base unit: spacing values in multiples of 4 imply `base = 4px`; multiples of 5 imply
`base = 5px`. Map the observed values onto the semantic scale xs, sm, md, lg, xl.

## Radius

Detect all distinct radius values and map them to sm, md, lg, full. Use `9999px` for fully rounded
tokens.

## Shadows

Capture shadows in full CSS syntax: write `0 4px 6px rgba(0,0,0,0.1)`, not "subtle shadow".
Downstream consumers need parseable `box-shadow` values.

- Do not flatten layered shadows: multiple `box-shadow` layers are preserved as-is, comma-separated.
- Record shadows as part of component tokens.

## Components

Document every observed state. Hover, focus, active, selected, and pressed each map to a separate
component entry, for example `button-primary` and `button-primary-hover`.

Common components to look for: buttons (primary/secondary/ghost), inputs (default/focused/error),
cards, navigation, links, tooltips, chips.

## Missing and ambiguous data

- If a token category is missing, skip it. Never invent placeholder values — fabricated values break
  the design system.
- If a site has light and dark modes, ask the user which theme to document. Never blend both into one
  DESIGN.md. If both are genuinely distinct, offer separate files.
- Auth-gated pages: restrict analysis to public marketing pages.
- SPA / client-rendered sites: use view-source plus the network tab to locate the CSS files.
- Compressed CSS: read values from the DevTools computed-styles panel instead of the source text.

## Overview coverage

The Overview section carries the design rationale that guides future decisions. Write 3-8 sentences
of design critique in this order: dominant surface, then typeface personality, then accent-color
behaviour, then depth approach, then the signature element. Do not skip it — without it the document
is only a token dump.
