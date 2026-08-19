# ccb codegen — lessons learned

Update when ccb gets something wrong. Keep compact — ccb reads this on every codegen run.

## Factory changes that affect existing builders

A diff in `CardTextBuilderFactory.cs` inside an existing `case TYPE:` block
(e.g. changed GAME_TAG reference, added SetTagRefType, new constructor args)
means an EXISTING Python builder needs updating — not a new builder.
Read the corresponding builder .cs file to understand the new behavior.

## Builder type discovery

1. `CardTextBuilderFactory.cs` → `new Xxx()` → builder class names
2. `Assets/Card.cs` → `CardTextBuilderType` enum → find integer value
3. **Always check `BuildCardTextInHand(EntityDef entityDef)` first** — this is the static path.
   `BuildCardTextInHand(Entity entity)` is runtime-only (with GameState), not relevant for card browser.

## Tag defaults

Most tags default to 0 when not present on a card. When a C# builder reads a tag
that the card doesn't have, `GetTag()` returns 0. Python equivalent: `tags.get(str(tag_id), 0)`.

Some tags have non-zero defaults (e.g., COST = card's base cost). Check the C# EntityDef
path to see if it uses a hardcoded default or reads from the entity.

## EntityDef (static) path conventions

- Runtime `GetController().GetTag(...)` → default 0 or base stat (e.g., 1/1 for Silver Hand Recruit)
- `GetJadeGolem()` → 1 (first Jade Golem)
- `m_noteMiniGuid` = cardID (e.g., "LOOT_051"), used for GUID-based string key matching
- Don't try to read dynamic stats from card tags — they're per-game, not per-card

## `@` semantics in card text

The `@` character has 7 different meanings in C# builders. Process order matters.

| Pattern | Types | Process |
|---------|-------|---------|
| Text separator (take after) | 1-2 | common_pipeline → split `@` |
| Text separator (take before) | 4,5,10,24,29,37,42 | split `@` → common_pipeline (24,42 split first; others pipeline first) |
| Value placeholder → tag | 7,25,31 | replace `@` with tag value → common_pipeline |
| String placeholder → GameStrings | 8,13 | replace `@` with GameStrings lookup → common_pipeline |
| Version separator (skip N) | 6,38 | common_pipeline → skip N `@` segments |
| Version separator (select N) | 16,28,33 | split `@` → take segment N → common_pipeline |
| `@` truncation after {N} | 32 | replace {N} → split at `@` → common_pipeline |

## Verification method

For each builder that uses GameStrings, check the C# EntityDef path:
- Does it actually call `GameStrings.*`? If not → no new strings needed
- Does it call but static values never reach that branch? → can simplify
- Does it call and static values reach it? → need the string, load from infra/strings
- `m_noteMiniGuid` appears as `GetCardId()` in C# → use for string key derivation

## String lookup

- `GameStrings.Get("GAMEPLAY_XXX")` → `strings.load(locale, "GAMEPLAY").get("GAMEPLAY_XXX")`
- `GameStrings.Get("GLOBAL_XXX")` → `strings.load(locale, "GLOBAL").get("GLOBAL_XXX")`
- `GameplayStringTextBuilder`: maps card GUID → GAMEPLAY prefix, EntityDef adds `"1"` for level 1
- **Don't hardcode** GAMEPLAY/GLOBAL strings. Only exception: game data is wrong (BONUS_EFFECTS plural → need singular)
- C# `GameStringTable.LoadEntry` applies `TextUtils.DecodeWhitespaces` (`\n`→real newline, `\t`→real tab) at load time. Python `strings.load()` does the same — strings already have real whitespace chars when your builder receives them.

## Hardcoded exceptions

These are intentionally hardcoded in `src/pipeline/card_text/renderer/`:
- `bonus_effects.py` — game has plural "Bonus Effects", rendering needs singular
- `minion_type_ref.py` — prevent game from deleting the GLOBAL key
- `game_strings.py` → `GAMEPLAY_UNKNOWN_CREATED_BY` — fallback placeholder, must survive game updates

## Common pipeline (don't modify)

These 3 steps run on every rendered text via `common_pipeline()`. They mirror C# `TextUtils.TransformCardTextImpl`:
1. Remove `[x]` prefix
2. Strip bonus markers (`$N`/`#N` → `N`)
3. Parse language rules (`|1(a,b)` → `a`, `|4(a,b)` → `a`)

Newline normalization (`\n` → space) is NOT in common_pipeline. It's applied by the pipeline caller
(`main.py`) only to `html_text` and `plain_text`. `export_text` preserves newlines for AlphaTool.

C# `TextUtils.DecodeWhitespaces` (`\n`→real newline) is handled at string load time in `strings.py`,
NOT in common_pipeline. Builders receive text with real newlines already decoded.

## DON'T

- Don't read game installation directory directly — use infra modules
- Don't hardcode tag IDs — search `GAME_TAG.cs` in full_cs
- Don't reinvent strip_html_tags / brace_escape — they're in the pipeline
- Don't add dependencies
- Don't modify pipeline code — only touch `src/pipeline/card_text/renderer/`
- Don't use `Entity` path logic for static rendering — always use `EntityDef` path

## 2026-07-07: SilverHandCardTextBuilder (type 46)

EntityDef path: `FormatSilverHandText(base.BuildCardTextInHand(entityDef), (1, 1))`
→ {0} → "1/1", {1} → ""

```python
def build_silver_hand(card_data, locale):
    raw = card_data["CARD"]["m_textInHand"][locale]
    text = common_pipeline(raw)
    text = text.replace("{0}", "1/1").replace("{1}", "")
    return text
```
