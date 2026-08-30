# Spine — العمود الفقري

**The execution map that keeps AI agents from losing context on long, multi-step work.**

![Spine hero](spine/assets/readme-hero.svg)

Spine is a Cursor / Codex skill that turns any complex, interdependent request into a **living tree map** — not a flat todo list. Every phase has explicit relationships (`depends_on`, `feeds`, `parallel_with`, `conflicts_with`), a verifiable completion criterion, and a single source of truth file (`SPINE_MAP.md`) that gets updated after every achievement.

> **العمود الفقري الذي يحمل أي مشروع معقّد من أوّله لآخره دون أن ينحني أو يُنسى.**

**[Live page →](https://open2loop.github.io/spine-skill/)**

---

## Why Agents Fail Long Tasks

Agents don't fail because step 17 is hard. They fail because they **lose the thread**:

- Forget a decision made twenty steps ago
- Don't notice that step 12 actually depends on step 5
- Mark a phase ✅ while its real completion criterion was never met
- Drift into side details far from the original goal

These are **context management** failures. The fix isn't "focus harder" — it's an external, written, relationship-explicit map the agent can re-read at any moment.

## What Spine Does

| Step | Name | Output |
|------|------|--------|
| **0** | Structural understanding | Relationship map of what exists (or the conceptual domain) |
| **1** | Atomic decomposition | Small, verifiable tasks with one completion criterion each |
| **2** | Tree map | Numbered phases with four explicit relationship types |
| **3** | Phase plans | Goal, completion criterion, tasks, execution steps per phase |
| **4** | Master plan | One document — `SPINE_MAP.md` — single source of truth |
| **5** | Execution discipline | No drift, no forgetting, no premature closure |

![Six mandatory steps](spine/assets/six-steps.svg)

## Four Relationship Types

A flat numbered list assumes step N depends only on N−1. Real projects don't work that way. Spine makes the graph explicit and machine-checkable:

![Relationship types](spine/assets/relationship-types.svg)

| Type | Arabic | Meaning |
|------|--------|---------|
| `depends_on` | يعتمد_على | Cannot start until prerequisite is ✅ |
| `feeds` | يغذّي | This phase's output is consumed downstream |
| `parallel_with` | يوازي | Safe to execute concurrently |
| `conflicts_with` | يتعارض_مع | Touches same resource — must serialize |

## Install

### Cursor

```bash
cp -R spine ~/.cursor/skills/
```

### Codex

```bash
cp -R spine ~/.codex/skills/
```

Then invoke in a prompt:

```text
Use $spine to decompose this feature into SPINE_MAP.md, then execute phase by phase without losing context.
```

## Example Prompts

```text
Use $spine to build a new user registration flow via phone number. Map existing auth patterns first, then execute.
```

```text
Use $spine on this multi-service refactor. I need explicit depends_on/feeds between phases and validate_map.py passing before any ✅.
```

```text
Use $spine to design the user flow for checkout. Start with the structural map (step 0) before writing any code.
```

## Validate Your Map

After building or updating `SPINE_MAP.md`:

```bash
python3 spine/scripts/validate_map.py SPINE_MAP.md
```

Checks for: dependency cycles, missing references, incomplete phases, `depends_on`/`feeds` mismatches, premature ✅ closure, and unresolved "⛔ يحتاج تأكيد" items.

## Structure

```text
spine/
├── SKILL.md                          # Core runtime (Arabic + English)
├── agents/openai.yaml                # Agent interface metadata
├── assets/
│   ├── spine-logo.svg
│   ├── readme-hero.svg
│   ├── six-steps.svg
│   ├── relationship-types.svg
│   ├── roadmap-template.md           # Copy → SPINE_MAP.md
│   └── example-user-flow-map.md      # Full worked example (phone signup)
├── references/
│   └── methodology.md                # Deep reference (cycles, parallel agents, recovery)
└── scripts/
    └── validate_map.py               # Structural validator
```

## When to Use

**Use Spine when:**

- Building a feature, system, or product
- Designing user flows
- Any interdependent multi-part task — even if the user didn't say "plan" or "roadmap"

**Skip Spine when:**

- Single-step, unambiguous tasks ("change this button color", "fix this typo")

## Token Efficiency

`SKILL.md` is the core runtime. Deeper references (`methodology.md`, templates, examples) load only when needed — sharp context without paying for every rule on every request.

## License

MIT — see [LICENSE](LICENSE).

---

<p align="center">
  <strong>Spine</strong> · العمود الفقري · by <a href="https://github.com/Open2Loop">Open2Loop</a>
</p>
