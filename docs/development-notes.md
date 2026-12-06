# Skill authoring reference

Consult this document when changing this repository's skills or validator. The current `scripts/validate_skills.py` is the executable source for validation behavior.

## Repository layout

Each root skill directory contains `SKILL.md` and optional `references/`, `examples/`, `scripts/`, and `assets/`. The directory name matches frontmatter `name`.

Discovery loads name and description. The skill body is loaded for a matching task; references, examples and scripts are consulted only when relevant. This document is an optional reference, not an always-loaded instruction layer.

## 4.1 Frontmatter

The existing validator accepts `name`, `description`, `version`, `license`, `allowed-tools`, and `agent_created`. Check its current whitelist before adding a key; host-supported keys and repository-accepted keys may differ.

Name uses kebab-case and matches the directory. Description explains what the skill produces and when it applies, including useful trigger phrases. Script paths should be relative to the skill installation, rather than a specific machine.

## Skill body and references

The current validator checks canonical English section headings and their order. Its section list includes Purpose, When to Use, When NOT to Use, Workflow, Decision Rules, Constraints, Verification, Output, References, and Examples. Priority, Stop Conditions, Scripts, Troubleshooting and Related Skills have conditional uses; consult the validator for exact requirements.

The validator's size limits are 200 lines and 1800 words. Longer background material belongs in references. Reference/example entries explain when to load the target; the validator also checks missing and orphan files.

Encoding checks reject replacement characters and Box Drawing characters. Within code fences, ASCII arrows avoid warnings. Existing content may use either Chinese or English.

## Validation and registration

```bash
python3 scripts/validate_skills.py
python3 scripts/validate_skills.py <skill>
python3 scripts/validate_skills.py --strict
```

The commands check frontmatter, headings, size, references, encoding and README consistency; `--strict` treats warnings as errors. New skill catalog entries are maintained in both `README.md` and `README.zh-CN.md`, including tree, table, count and guide entries.

Keep workflow instructions in the matching skill and tool-specific calling details in tool definitions. Examples should add useful task context rather than repeat the tool's call format.
