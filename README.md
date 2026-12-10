# capa-normativa

> **Status:** frozen at v0.17.0. Kept as a portfolio piece; it no longer receives changes.

[![CI](https://github.com/Guille1799/capa-normativa/actions/workflows/ci.yml/badge.svg)](https://github.com/Guille1799/capa-normativa/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10 | 3.12 | 3.14](https://img.shields.io/badge/python-3.10%20%7C%203.12%20%7C%203.14-blue.svg)](https://github.com/Guille1799/capa-normativa/blob/main/.github/workflows/ci.yml)

**What it is:** A Python library for programs that follow rules taken from studies or regulations.
Usually those numbers are written straight into the code, and after a while nobody knows where they
came from. Here the program asks for them instead — say, "how much protein should this person eat?" —
and gets back the number, the study it comes from, and how reliable that study is.

**How it works:** The rules live in their own file, each one with its source and how strong the
evidence is. When the program starts, the library checks every rule: if one is badly written, the
program won't start at all. And a rule backed by weak evidence can't be shown as a firm recommendation.

**Status:** active (reviewed 2026-10-20).

**How to run:** `pip install git+https://github.com/Guille1799/capa-normativa.git@v0.17.0`, or from a
clone: `pip install -e ".[dev]"` and `python -m pytest -q`.

**Notebook:** private, outside this repo. Design decisions are in `docs/decisiones/`.

**What it demonstrates:** That you can make a program refuse to run on bad rules, instead of finding
out later that it gave wrong advice.

> Versión en español: [README.es.md](README.es.md)
>
> **Outside knowledge that governs code, as verifiable data.** For systems whose behaviour
> depends on knowledge that comes from outside them — scientific literature, methodology,
> regulation — and which contradicts itself, changes over time, and applies differently
> depending on the subject.
>
> The code stops holding the numbers. It asks a registry, and gets **the value together with
> where it came from and how strong the evidence is**. Three things follow, and they are
> properties of the type rather than conventions someone has to remember:
>
> 1. **A malformed norm is never constructed.** If the registry does not load, the program
>    does not start — rather than starting and being wrong later.
> 2. **A recommendation resting on weak evidence cannot be phrased as a firm one.** The
>    registry raises instead of returning it.
> 3. **A value that fell back to a default says so**, so a general answer is never mistaken
>    for one computed for this particular subject.
>
> The code block below reads the same in any language. `resolve()` returns the value, the
> evidence behind it, how certain that evidence is, and whether it was a fallback.

```python
from capa_normativa import NormRegistry

NORMS = NormRegistry.load("norms/")           # falla al arrancar si algo está mal

r = NORMS.resolve("watch_threshold", kind="alpha")
r.value        # 25.0
r.evidence     # ('EV-0007', 'EV-0009')
r.certainty    # 'baja'  → nunca podrá ser una recomendación fuerte
r.is_fallback  # False   → hubo rama específica para este sujeto
```

## Contents

- [Two modules](#two-modules)
- [`init`](#init--start-here-if-you-dont-have-a-registry-yet) · [`emit`](#emit--if-your-consumer-is-not-python) · [`validate`](#validate--check-the-registry-without-starting-the-app-and-warn-about-what-is-about-to-expire)
- [The watchdog (`vigilante`)](#the-watchdog-vigilante--start-here-if-all-you-want-are-the-checks)
- [Illegal states that cannot be constructed](#illegal-states-that-cannot-be-constructed)
- [Writing norms](#expressiveness-deliberately-poor)
- [Structure](#structure) · [Running the tests](#running-the-tests) · [Installation](#installation) · [Upgrading](#upgrading) · [Origin](#origin)

Why each rule exists, the failure that produced it, and the per-version migration notes are in [the decision record](docs/decisiones/POR_QUE_ES_ASI_2026-10-31.md).

---

# Two modules

One artifact, two modules, and **they never import each other** (verified by a test that
checks it via AST — a boundary that is not verified is a boundary that drifts):

| Module | What it does | When it runs |
|---|---|---|
| **`capa_normativa`** — the registry | the numbers live as data with provenance and an expiry date. **Fail-fast**: if something is wrong, the program does not start | in your process, at startup |
| **`capa_normativa.vigilante`** — the watchdog (`vigilante`) | **deterministic** checks over a repo. **Enumerates** findings instead of stopping at the first error | in pre-commit, in CI, or by hand |

## `init` — start here if you don't have a registry yet

```bash
capa-normativa-init norms/            # crea schema.yaml, evidence.yaml y norms.yaml
capa-normativa-validate norms/        # y compruébalo: sale verde tal cual
```

It generates the three YAML files **commented and valid**: they load and resolve without
touching anything. They include **both forms that exist** — a constant norm with evidence,
and one that branches on a subject attribute — because with only one form, the first real
norm that branches gets written by guesswork.

**A generator whose output does not validate is worse than not having one**: your first
experience would be an error in a file the package just handed you, and you would not know
whether the problem is yours or the example's. A test pins this down, and it is the one test
that can never be relaxed.

- **It never overwrites.** If files already exist, it exits with `1` and **touches none of
  them** — all-or-nothing, because a half-overwritten registry is worse than one left
  untouched. Use `--forzar` (force) if you really mean it.
- **It carries no one's domain.** The examples are deliberately generic (a test checks this):
  putting nutrition or training thresholds in here would tie the package to its first tenant.

The comments explain **why** each field exists, not just what it accepts — in particular
that `subject_dimensions` is a **closed list**, that this is the only thing preventing norms
from chaining into each other, and that an expired `expires` **stops the application from
starting**.

## `emit` — if your consumer is not Python

The registry is read with `load()`+`resolve()` **inside a Python process**. `emit` exports
the constants to another language **together with their provenance** — for a TypeScript
frontend, R thresholds, or a universal JSON file. Each call takes a `--formato` (format) and
a `--salida` (output path):

```bash
capa-normativa-emit norms/ --formato typescript --salida frontend/norms.ts
capa-normativa-emit norms/ --formato r          --salida R/constants.R
capa-normativa-emit norms/ --formato json       --salida build/norms.json
capa-normativa-emit norms/ --formato python     --salida app/norms_gen.py
```

**And this is what keeps `emit` from becoming a new problem:**

```bash
capa-normativa-emit norms/ --formato typescript --salida frontend/norms.ts --check
```

`--check` (check) does not write: it **re-emits and compares**. If the result differs, it
exits with **1**. Commit the generated file **and put `--check` in CI** — this is the same
pattern as `protobuf`, `OpenAPI`, and `kubernetes/hack/verify-codegen.sh`. **Without
`--check`, `emit` adds one more artifact that can drift, which is exactly the problem this
package exists to prevent.**

Each value comes out with its unit, its evidence IDs, its certainty, its strength, and its
expiry date:

```typescript
/** puntos porcentuales de grasa · ev=EV-0113 · certeza=baja · condicional · caduca=2027-01-30 */
export const BIA_MEASUREMENT_ERROR_MARGIN = 3.0 as const;
```

> **If `emit` only exported numbers, it would have reinvented the problem in a new place.**
> A generated `EA_FLOOR <- 30` is the same magic number, with a build step in between.

**It only emits the constants** (the ones that do not branch on the subject). One that
branches cannot be dumped without reproducing its decision table and its hit policy in every
language, so **it is not emitted, and it appears in `omitidas` (omitted) with its reason** —
a silent absence would make the generated file look complete when it is not. Against the
first tenant's real registry, measured on **2026-08-30**: **116 constants emitted, 42
omitted**, each with its reason. And **anything the registry would not serve is not emitted
either**: retired and blocked norms stay out, or `emit` would be a back door.

## `validate` — check the registry without starting the app, and warn about what is about to expire

```bash
capa-normativa-validate norms/                          # 0 válido · 1 problemas · 2 no se pudo
capa-normativa-validate norms/ --avisa-en 90            # horizonte del aviso (por defecto 60 días)
capa-normativa-validate norms/ --falla-si-caduca-en 30  # para CI: el aviso pasa a ser un GATE
capa-normativa-validate norms/ --json                   # para consumo por máquina
```

**This is not `load()` under another name.** It covers two gaps that `load()` leaves open,
and neither is cosmetic.

`validate` calls the same validator `load()` uses (it reimplements no check), enumerates errors per norm instead of stopping at the first, and warns before a `vigente` norm expires, because an expired one makes `load()` raise and the application will not start that day. Expiring soon is a warning, not an error, until you set `--falla-si-caduca-en`. Only norms that emit a value count for the gate: an expired `retirada` or `bloqueada` norm is reported but does not fail it. Reasoning and first-run findings are in [the decision record](docs/decisiones/POR_QUE_ES_ASI_2026-10-31.md).

## The watchdog (`vigilante`) — start here if all you want are the checks

It does not need the registry. It works on any repo, even without a single `.yaml` file.

```bash
capa-normativa-vigilante <ruta>                      # todos los detectores
capa-normativa-vigilante <ruta> --detector sintaxis  # uno solo
capa-normativa-vigilante <dir-de-md> --detector punteros --tambien ../otro/docs
capa-normativa-vigilante <ruta> --json               # salida para consumo por máquina
```

**Output contract**, because the intended consumer is an agent with no context:

| Code | Means | What to do |
|---|---|---|
| **0** | clean | nothing |
| **1** | there are findings | fix them: each finding **says what to do** |
| **2** | could not run | investigate: "it failed" and "it found things" demand opposite reactions |

### The detectors

| Code | Catches | Note |
|---|---|---|
| **`SYN001`** | a versioned `.py` file that does not parse | it caught a **two-month-old** `SyntaxError` that no other mechanism had seen |
| **`PTR001`** | a `§N.M` pointer that does not resolve | it does not check that the section *says* what is attributed to it — that is not automatable — it checks that it **exists**. It walks the tree **depth-first** (see the warning below) |
| **`SEC001`** | a credential with a recognizable shape in a versioned file | it scans **everything** versioned, reports included. The finding **never contains the secret**. A `# nosec` at the end of the line suppresses it |
| **`TRI001`-`TRI007`** | the **ratchet** (`trinquete`): a declared debt that can only shrink | this is an API, not a subcommand: it needs your baseline and your extractor. See below |
| **`SEM001`** | a constant whose **name** says `..._CAP` (cap) but resolves a norm with `semantics: suelo` (floor) — or the other way round | this is an API: it needs the `slug → semantics` map for **your** registry. See below |

### `SEM001`, `PTR001`

`SEM001` needs a `slug → semantics` map built from **your** registry; the watchdog does not read the registry format. With no map it returns `[]`, so test that your map arrives full (`assert len(mapa) >= N`). It requires a semantic word in the constant's name (`_CAP`, floor) **and** the opposite polarity declared on the norm; bare `_MIN`/`_MAX` are deliberately not in the vocabulary. Unknown slugs are ignored.

```python
from capa_normativa.vigilante import revisar_semantica

# El mapa sale de TU registro en una línea. Se pasa (no se lee) para que el vigilante
# no conozca el formato del registro: la frontera entre los dos módulos es del paquete.
mapa = {s: NORMS.norma(s).semantics for s in NORMS.slugs()}
for h in revisar_semantica("backend", mapa):
    print(h)
```

`PTR001` walks the directory tree depth-first and counts the headers of subdirectories as valid targets. References to sections of other documents (`DMN §10.3`) come out dangling unless you put the document name in capitals in front or declare its corpus with `--tambien`. It never guesses what is yours.

### The ratchet (`trinquete`)

An absolute gate exits red on day one and **gets turned off**. The ratchet calibrates itself
against the current state and only forbids things getting worse, so it can enter a repo that
already has debt without blocking it. And it does not die of alert fatigue: it does not ask
for attention on every event, it only asks that a number never goes up.

```python
from capa_normativa.vigilante import Trinquete

t = Trinquete("tests/const_baseline.json", tope=206,
              vocabulario={"norma", "tecnica", "mundo", "clasificador"},
              que_migrar_a="engine/norms/norms.yaml")

for h in t.revisar(mi_extractor_de_constantes()):
    print(h)          # cada uno con su código estable y su arreglo
```

The **extractor and the vocabulary are yours**: this module does not know what constants your
domain has. It checks six things, and **each one came from a real failure**: new entries ·
values changed without changing the name · **stale entries** (an entry that no longer exists
is a *re-entry permit*: without this check, what has already been migrated can be hand-written
back in and nothing objects) · the ceiling exceeded · entries with no explanation for why
they are still there · and **a ceiling set too loose**, because a ceiling above the real
count is just decoration.

What it **cannot** do, and the message says so instead of hiding it: tell apart *"the debt
grew"* from *"the instrument stopped being blind."* That is a question of intent, and intent
cannot be computed.

### Wiring it into a pre-commit hook

```bash
#!/bin/sh
capa-normativa-vigilante . --detector sintaxis --detector secretos || exit 1
```

⚠️ **Local hooks are a courtesy: the copy that can actually block is the one in CI.** A
pre-commit hook is skipped with `--no-verify`, and it does not exist in anyone else's clone.

### Why deterministic, and not an LLM

A detector that changes its mind **is just one more live response**: it makes the problem it
is meant to solve worse. And it costs no tokens, so it keeps working when the budget runs
low. The watchdog's modules have a test that verifies, via AST, that **they import nothing
network-related** — the rule is mechanized, not trusted on faith.

## Illegal states that cannot be constructed

Each one corresponds to a real, observed failure mode:

| It cannot be built if… | This avoids |
|---|---|
| `strength: vinculante` (binding) with weak certainty | treating as dogma what the evidence does not support |
| weak certainty with no expiry date | fragile knowledge staying forever |
| an active (`vigente`) norm is **expired** | "review this some day" never arriving |
| a branch cites no evidence | numbers with no provenance |
| evidence that **does not exist** is cited | dangling pointers |
| **the unknown-subject branch is missing** | **specifying only for the subject in front of you** |
| two norms share an identifier | silent collisions between documents |
| there is a declared contradiction with no resolution | collecting conflicts and never adjudicating them |
| a retired norm is read | the fossil comment that outlives its own supersession |
| logic sneaks into a condition | turning this into a rules engine |
| **two branches match the same subject** | the file's order deciding the value |
| **a norm branches on another norm** | **chaining rules through the back door** |
| **two ranges overlap** (`">=40"` and `">=60"`) | a subject of 70 getting the value of the wrong band |
| **a range is empty** (`"[5,3]"`) | a dead branch silently falling through to the wildcard |
| **a key is not recognized** (`valeu:`, `certainy:`) | what is written and what the registry does no longer matching |
| **a `status` is not recognized** (`vigent:`) | a typo silently disabling the expiry check |
| **a pointer points to a norm that does not exist** | sending the reader to something that is not there |
| a **blocked** (`bloqueada`) norm is read | resolving a conflict behind the scenes, by file order |
| **a norm declares more certainty than its evidence supports** | **the certainty scale being purely decorative** |
| two evidence entries share an `id` | collisions in the layer that is never deleted |
| an old citation is marked as recent | citing a classic without saying it is one |
| **a call asks for an undeclared dimension** | **a caller's typo silently falling through to the wildcard** |
| there are **two** unknown-subject branches | the file's order deciding the default value |

## What it deliberately does NOT do

- **It runs no logic.** It returns a value and where it came from.
- **It does not chain norms.** Chaining is done by the calling code, where it can be
  debugged.

This is the difference from a rules engine. Twenty years of documented experience show that
those systems fail exactly there: once rules start depending on each other, priorities,
loops, and impossible-to-debug chains appear, and teams end up going back to plain code.
Here the logic stays in your own language; only **the values and their backing** come out.

Since **v0.2.0** that is not a promise but a check — see `subject_dimensions`.

## Expressiveness, deliberately poor

A condition can only be a **wildcard**, a **simple equality**, or a **numeric range**
(`">=100"`, `"[10,100)"`), **over a declared subject dimension**. Nothing more — no
disjunctions, no composition, no evaluation order. The limit **lives in the code**, not in
the documentation: trying to sneak in an operator fails.
Keys that matter when writing norms (history of each in [the decision record](docs/decisiones/POR_QUE_ES_ASI_2026-10-31.md)):

- `schema.yaml` declares the closed `subject_dimensions: [kind, mode, size]`; a `when` key outside it, or a call to `resolve()` with an undeclared dimension, fails.
- Ranges must not overlap and must not be empty; at most one unknown-subject branch per norm; unknown keys and unknown `status` or `strength` values are rejected; `replaced_by` must point at a real norm (`[]` means no replacement).
- `status: bloqueada` with `blocking:` (reason, conflicting evidence) makes `resolve()` raise `BlockedNormError`; its branches may overlap because they are the candidates.
- Optional evidence checks: declare `evidence_certainty_field`, `evidence_year_field`, `evidence_recent_field` and `recency_horizon` in `schema.yaml` and a norm cannot claim more certainty than its best source.
- `strength: precautorio` requires `precaution:` text and rejects strong certainty. Consumers use `norm.is_binding`, never `strength == "vinculante"`.
- `resolve()` returns copies, and `0`, `False` and `""` count as values, not as missing data.

## Missing backing, declared as such

Most constants in a real system have no source. If the registry rejected them outright, they
would stay hidden in the code — the very problem this started from. So they can enter with
`certainty: sin_respaldo`, in exchange for **saying where they came from**:

```yaml
certainty: sin_respaldo
provenance_note: >
  Nadie sabe de dónde salió. Estaba en el código sin cita ni comentario.
```

*"Nobody knows"* is a valid answer, and a far more useful one than silence. And because it
sits below the weak-certainty threshold, it inherits two things for free: it can never be
binding, and it **always expires**.

> The goal is not for everything to have evidence. It is for **the absence of evidence to be
> visible, to expire, and to never govern as if it were dogma**.

### …and declared PER BRANCH (v0.14.0)

Until this point that was all-or-nothing **at the norm level**, so *"this branch is backed
and that other one is just convention"* could not be written down: a mixed norm had to lie in
one direction or the other — inflating the certainty of the unsupported branch, or erasing
the real backing of the other one.

```yaml
certainty: sin_respaldo          # = la de su rama MÁS DÉBIL
branches:
  - when: {mode: alfa}
    value: 3
    certainty: moderada
    evidence: [EV-A]
  - when: {mode: any}
    value: 9
    certainty: sin_respaldo
    provenance_note: convención del motor — es lo que el código hace hoy, sin fuente
```

And where this is paid off is in `resolve()`: **the certainty and the provenance you get
back are the ones from the branch that answered**, not the norm's own.

Three rules hold this in place, so the new field cannot become a free-floating label:

- **Each branch answers for ITS OWN evidence.** The check that no one claims more than their
  source supports used to look at the **union** of all branches — i.e. the best source across
  the whole norm — so a branch citing only a thin source travelled with the certainty
  supported by its sibling's source instead. Now it is checked branch by branch.
- **The norm's certainty is that of its weakest branch**, and the declared value is checked
  against it. It is still written by hand instead of computed: it is what a human reads in
  the diff, and what needs to be stopped is not that it exists — it is that it lies.
- **`strength` is NOT split per branch.** The consumer reads `norm.is_binding` without
  knowing which branch answered, so a binding norm with one unsupported branch would force
  obedience to a number nobody actually backs. If one band of the subject really can be
  binding and another cannot, **that is two norms with disjoint `when` clauses**, one
  declaring `null` where the other governs.
## Data governance: where each value comes from

This is the discipline that data governance asks of an AI system's data, applied to the rules
of a program: every number says where it comes from, what it assumes, and when it has to be
looked at again.

- **Lineage.** `resolve()` does not return a bare number: it returns the value, the evidence
  behind it (`evidence`), how strong that evidence is (`certainty`) and whether a specific
  branch or the wildcard answered (`is_fallback`). Each evidence entry cites its source and
  what the source literally says.
- **Declared assumptions.** A number with no source enters with `certainty: sin_respaldo` and a
  `provenance_note` saying where it came from. Weak values expire: a norm below the
  weak-certainty threshold must carry `expires`, and once that date passes the registry does
  not load.
- **Visible gaps.** What has no backing is marked as such, branch by branch, instead of hiding
  in the code.

For example, the mixed norm from the tests (`tests/test_procedencia_por_rama.py`):

```yaml
- slug: mixta
  title: una rama respaldada, otra convención
  status: vigente
  strength: condicional
  certainty: sin_respaldo          # that of its weakest branch
  expires: "2030-01-01"            # mandatory: it is weak
  branches:
    - when: {mode: alfa}
      value: 3
      evidence: [EV-A]             # "Autor A 2021": "vale 3 en modo alfa"
      certainty: moderada
    - when: {mode: any}
      value: 9
      certainty: sin_respaldo
      provenance_note: "convención del motor: es lo que hacía el código, sin fuente"
```

Read against Article 10(2) of [Regulation (EU) 2024/1689](https://eur-lex.europa.eu/eli/reg/2024/1689/oj)
(the AI Act), which requires data governance practices concerning:

| Art. 10(2) | In the norm |
|---|---|
| (b) "data collection processes and the origin of data" | `evidence: [EV-A]` and that entry's citation |
| (d) "the formulation of assumptions, in particular with respect to the information that the data are supposed to measure and represent" | the `provenance_note` of the unsourced branch |
| (h) "the identification of relevant data gaps or shortcomings that prevent compliance with this Regulation, and how those gaps and shortcomings can be addressed" | `certainty: sin_respaldo` on the branch and the norm, and `expires`, which forces a review |

**Limit.** This is an analogy, not an application: capa-normativa is not an AI Act compliance
tool and does not govern training data. Its certainty vocabulary comes from GRADE, and its
norms are usually about nutrition or exercise training. What it shares with Article 10 is the
discipline: every value says where it comes from.

## Structure

**The registry** reads three files from whatever directory you pass it:

- `schema.yaml` — the certainty scale and the subject dimensions, **declared, not
  hard-wired**: each domain uses its own.
- `evidence.yaml` — what the sources say. **Append-only.** It governs nothing directly.
- `norms.yaml` — what *your* system does. This is the only file the code is allowed to cite.

**The watchdog** reads none of that: you pass it a path, and it works on whatever git knows
about.

## Running the tests

```bash
git clone https://github.com/Guille1799/capa-normativa.git
cd capa-normativa
pip install -e ".[dev]"
python -m pytest -q
```

Some tests check things specific to the author's machine and say why when they skip. CI runs the suite on Python 3.10, 3.12 and 3.14 (the reason for each is in `.github/workflows/ci.yml`) and runs the watchdog over this repository.

## Installation

```bash
pip install git+https://github.com/Guille1799/capa-normativa.git@v0.17.0
```

This installs both things: the registry (`from capa_normativa import NormRegistry`) and the
`capa-normativa-vigilante` command.

> ⚠️ **Do not install `v0.10.0`.** Until 2026-08-14 this block pinned that tag, which predates
> **SEC001** (added in `v0.13.0`) and carries the tree-walking bug described above: **it only
> looked at the top level** of the tree. The clean-environment verification from 2026-08-11 was
> real, but it was run **against that old tag** — the note is kept because the method still
> holds, not the version.

<details>
<summary>Sin instalar nada, desde un clon</summary>

```bash
PYTHONPATH=src python -m capa_normativa.vigilante.cli <ruta> --detector sintaxis
```
</details>

## Upgrading

Breaking changes and per-version notes (v0.1.0 to v0.14.0) are in [the decision record](docs/decisiones/POR_QUE_ES_ASI_2026-10-31.md). Do not install `v0.10.0`: it predates `SEC001` and its `PTR001` only looked at the top level of the tree.

## Origin

Extracted from a training-and-nutrition prescription system where the same parameter kept
getting re-decided in every work session, and where values tended to drift toward fitting
the one user the system had. Both problems turned out to be the same one: **a contradiction
between sources that gets resolved by picking one number produces a system tailor-made for
one person; resolving it by branching produces one that works for anyone.**

**How this was built.** Most commits here are co-authored with an AI assistant, and the commit
trailers say so. The English README is a translation of the Spanish original
([README.es.md](README.es.md)). The registry's own rule applies to the registry itself: a value
should arrive with where it came from.

MIT.
