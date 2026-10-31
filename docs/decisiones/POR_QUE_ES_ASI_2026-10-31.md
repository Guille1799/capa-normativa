# Why it is the way it is

Rationale and measured failures moved out of the README on 2026-10-31. The README says how the package works and how to change it; this file keeps the reasoning behind each rule, with the version and the failure that produced it. Text is unchanged from the README at that date.

## validate: why it exists and what it found

#### ① An expired norm is a production outage, and nothing announced it

A `vigente` (active) norm whose `expires` has already passed **makes `load()` raise**: on the
day it expires, **the application does not start**. That design is deliberate — it is the
*"refuse to serve what's stale"* half of the gettext model — but without advance warning it
is a landmine: the mechanism that protects you from stale information shows up as a
deployment failing on a Tuesday, with no apparent link to anything you touched.

**`--avisa-en` (warn-within) is the other half**, and `--falla-si-caduca-en`
(fail-if-expiring-within) turns it into a CI gate. Expiring soon **is not** an error — if it
were, someone would just turn the warning off — so it exits green with a warning until you
decide otherwise.

The gate looks **only at norms that EMIT a value** (v0.16.1). An expired `retirada` (retired)
or `bloqueada` (blocked) norm is still reported — a dead date in the YAML lies to whoever
reads it — but it does not fail the gate: it emits no value, so its expiry cannot break
anything downstream. Up to v0.16.0 it did fail the gate, and that turned it red for no real
reason: on a norm that does not emit, the date that matters is `retirement`, and giving it an
`expires` on top only duplicates a date that governs nothing.

#### ② `load()` stops at the first error; whoever writes the YAML wants all seven

Same split as between the registry and the watchdog: the registry **stops**, because its job
is to refuse to start; this **enumerates**, because its job is to let someone fix a file.

Errors are enumerated **per norm**, since norms are independent. Errors in `schema.yaml` and
in the evidence file are **not** enumerated that way, and this is deliberate: everything else
depends on them, so continuing past a broken schema produces a cascade of derived errors that
buries the one that actually matters.

> ⚠️ **It does not reimplement any check**: it calls the same validator `load()` uses. Two
> validators that are supposed to be equivalent drift apart, and then `validate` would say
> green over a registry that does not start — worse than not having it. A test checks this
> via AST.

#### What it found on its first run

Against the first tenant's real registry, and without starting their application:

```
✗ [working_sets_by_mode] rama #0 viaja con certainty='baja' pero la MEJOR evidencia
  que ELLA cita es 'muy_baja'.
```

A branch that **presented itself as more reliable than its own single source**, inheriting
certainty from the branch next to it. It would have stopped the app from starting once the
package was updated. That is exactly the use case: finding out beforehand, without standing
anything up.


## SEM001: the correct migration to the wrong number

#### `SEM001` — the correct migration to the wrong number

This is the youngest detector (`v0.13.0`), and it comes from a **measured** failure, not an
imagined one.

While migrating a constant called `_PLANNED_LOAD_CARB_GKG_CAP` — a **cap** on extra
carbohydrate — the triage tool proposed it as a candidate for the norm
`carb_floor_g_per_kg_ffm`, which is a daily **floor**. Both were worth `1.5`, and the
candidacy looked reasonable: same value, and the names share the word `CARB`. The only thing
that stopped it was reading the comment at the call site.

Afterwards, we measured what would have happened without reading it. The wrong migration was
carried out with the full ritual, and the project's gate was run:

```
2634 passed, 1 skipped, 1 xfailed
```

**Green.** And it makes sense: the entire harness checks that the **value** does not change,
and the value was `1.5` before and `1.5` after. **Nothing looked at the meaning.** The error
would have stayed permanent and invisible — a ceiling working as a floor, with a false
provenance and the look of something already solved.

Worse: the condition that makes this possible — the two numbers matching — is exactly the
condition that makes a value-based triage propose it to you. **This is not a rare failure:
it is this kind of work's natural failure mode.**


## SEM001: how it stays quiet and what it does not cover


**How it stays quiet.** It requires **two** conditions at once: that the name carries a word
of *semantic* polarity, and that the norm declares the opposite one. Measured at the time
against a real 81-norm backend, it gave **0 findings** — and it catches the case above the
moment it is introduced. A slug that is not in your map is **silently ignored**, so you can
pass a partial map without generating noise.

Bare `_MIN` and `_MAX` are **not** in the vocabulary, and this is deliberate: in the source
project, that same temptation flagged 100% of the constants, because they are almost always
sample sizes (`_MIN_READINGS`). A signal that fires on everything signals nothing.

> ⚠️ **What it does NOT cover, and it is worth being clear about it so it is never mistaken
> for coverage:** two constants that answer different questions when **neither** is called
> cap nor floor — four protein doses (pre-workout, post-workout, before sleep…) are all "grams
> of protein," and to this detector they are invisible. There, the only defence is still
> **reading the comment at the call site**. This detector closes **one** class of failure: the
> one that could be made deterministic.

> ⚠️ **With no map, it returns `[]`.** That is the silent no-op, so **check with a test that
> your map actually arrives full** (`assert len(mapa) >= N`). A gate that finds no data of its
> own passes green without having looked at anything, and that is exactly the failure mode
> this package exists to prevent.

## PTR001: what counts as the corpus

#### ⚠️ About `PTR001`: what counts as "the corpus"

**It walks the directory tree depth-first** (excluding `node_modules`, `venv`, `.git`, and the
like), and the headers of subdirectories **also** count as valid targets.

> **In `v0.10.0` it did NOT walk the tree**: it only looked at the top level. Over a `docs/`
> with subfolders it said **"clean, 0 findings"** and exited with **0**, while there were
> **8 dangling pointers** one folder down. A false negative is the worst possible failure for
> a detector: it hands out confidence. **If you are on `0.10.0`, update.**
>
> It was found by a context-free agent adopting the package with only this README — not by
> the detector's own tests, whose corpora were all a single level deep. *The shape of the
> test copied the shape of the bug.*

And a consequence worth knowing: walking the tree depth-first surfaces **references to
sections of other documents** (a spec, a standard) written with no prefix. Those come out as
dangling, and that is a legitimate false positive. Two ways out: put the document name in
front, in CAPITALS (`DMN §10.3`), or declare its corpus with `--tambien` (also / include-too).
**The detector never guesses what is yours: you tell it.**

## Expressiveness, deliberately poor: the history by version (v0.2.0 to v0.8.0)

#### `subject_dimensions` — why it exists (v0.2.0)

`schema.yaml` declares the **closed** list of subject attributes a norm is allowed to branch
on:

```yaml
subject_dimensions: [kind, mode, size]
```

Without it, *"a norm cannot reference another norm"* held by discipline, not by
construction: the registry checked the **shape** of a condition but could not see its
**meaning**. To the parser, `{otra_norma: ">=0.30"}` was a perfectly valid range — and it
passed. This was found while using the registry in production, looking for it on purpose; it
slipped through on the very first attempt.

As a bonus, it catches **dimension typos**, which were the worst possible failure mode: a
misspelled key never matches, so it silently fell through to the fallback and returned the
default value with nothing failing.

> **Breaking, relative to v0.1.0**, and deliberately so: making it optional would have left
> the hole open by default, which is the exact shape of a limit that stops nothing. Migrating
> is one line — the union of the `when` keys you already use.

#### Overlapping ranges (v0.3.0)

Up to v0.2.0, *"two branches cannot match the same subject"* was checked by comparing **sets
of pairs**: it caught equality and subsumption, but two ranges are different literals, and
they coexisted peacefully. With an axis split into bands, that is not a missing warning, it
is the **wrong answer, given silently**:

```yaml
- when: {age_band: ">=40"}   # master
- when: {age_band: ">=60"}   # adulto mayor   ← nunca se alcanzaba
```

A subject aged 70 got the value from the first branch in the file. Now the question the
parser actually asks is the one that matters — **does any subject satisfy both branches?**
— resolved with interval arithmetic over the range grammar. Two conditions over different
dimensions do not get in each other's way; a clash can only come from shared keys.

The **empty range** is now also rejected (`"[5,3]"`, `"(4,4)"`): a branch that can never
match falls through to the wildcard and returns a plausible value that is not actually its
own.

Not breaking: if your ranges were already disjoint, nothing changes. If they were not, you
had a bug.

#### Unknown keys (v0.4.0)

The parser accepted any key it did not understand and **silently discarded it**. This was
found while trying to put `certainty` on a **branch**: it was accepted, thrown away, and
`resolve()` kept returning the norm's own certainty — whoever wrote it believed they had
branched the confidence level, and had done nothing at all.

The worst case was a typo in `value`:

```yaml
- when: {kind: alpha}
  valeu: 55.0          # la norma CARGABA y emitía None
```

…indistinguishable from a deliberate `value: null`. Now neither one builds, and the error
message suggests the correct key.

**Declared limitation:** inside `adjudication` and `retirement`, keys are still free-form.
They are prose metadata — who adjudicated, over what conflict, why — and they do not govern
what the registry emits, so a typo there is cosmetic.

Not breaking: it only rejects keys that were already being ignored.

#### Real statuses and real pointers (v0.5.0)

Three holes from the same family — *what you declare has to be real*:

**`status` only accepts known values.** This is not tidiness: expiry was checked with
`if status == "vigente"`, so a typo **disabled it**. `status: vigent` with a past date used
to load and keep emitting.

**Pointers point at something that exists.** `retirement.replaced_by` was not validated, and
the damage was not passive: the retirement error **builds its message using the pointer**
and shows it to the reader as if it were help (`→ usa: norma_que_no_existe`). Now
`replaced_by: []` is a valid value — *"there is no replacement"* is a legitimate answer — but
it has to be written; before, the message suggested it while also rejecting it.

**`bloqueada` (blocked) genuinely exists.** A norm with conflicting, unadjudicated evidence
**refuses to emit**:

```yaml
status: bloqueada
blocking:
  reason: dos fuentes dan cortes distintos y nadie ha adjudicado
  conflicting_evidence: [EV-001, EV-002]
```

```python
NORMS.resolve("mi_umbral", kind="alpha")   # BlockedNormError, con el motivo dentro
```

Emitting there would mean resolving the conflict behind the scenes, by picking whichever
branch the file lists first. A norm **either has a value, or is explicitly blocked — never
ambiguous.**

Its branches **can** overlap, and that is not an exception but the intended meaning: they
are the conflicting candidates. Requiring disjoint branches here would be asking it to
already be adjudicated, which is exactly what it declares itself not to be. It is not
required to expire either: on a norm that emits nothing, expiring means nothing.

Not breaking: `bloqueada` is new, and the other two only reject what was already broken.

#### Layer ① evidence, finally verified (v0.6.0)

For five versions, the parser checked **only the IDs** of the evidence. Everything else —
what the source says, what year it is from, how reliable it is — went in with no one looking
at it.

The serious part was this: **a norm's certainty was self-declared**. R1 stops something
`vinculante` (binding) from having weak certainty… and all it took to get around that was
writing `alta` (high) by hand, even if all the cited evidence was the weakest on the scale.
The whole scale was decorative.

```yaml
## schema.yaml — todo opcional. El registro no sabe cómo se llaman TUS campos.
evidence_certainty_field: certeza
evidence_year_field: anio
evidence_recent_field: reciente
recency_horizon: 2018
```

With that declared: a norm cannot claim more than its best source supports, two entries
cannot share an `id`, and an old citation cannot be marked as recent — citing a classic is
fine, disguising it is not.

**Genuinely opt-in**: without declaring the fields, behaviour is the same as in v0.5.0.

#### The other half of the contract: `resolve()` (v0.7.0)

Six versions spent protecting what gets **written** into the YAML. No one looked at what
happens when the code **asks** — and that was half the contract left uncovered:

```python
NORMS.resolve("pain_threshold", tisue="tendon")   # errata del llamante
```

…was silently ignored and fell through to the wildcard. This is the same typo that
`subject_dimensions` closed off from the other side, and **worse**: you write the file once,
but a mistyped call can sit in any one of the thirty places that query the registry. In a
banded norm, the wildcard means *"no data,"* so the typo turns a real signal into silence.

Alongside it, three more from the same family:

- **`0` is no longer "missing data."** `missing` was computed by truthiness, so a zero, a
  `False`, or an empty string all counted as *"you gave me nothing."* A zero is a value.
- **The registry hands out copies, not its own insides.** `value` and `matched` were
  references: a `.append()` by whoever asked changed the norm for everyone. This was the
  literal negation of *"there is only one copy."*
- **At most ONE unknown-subject branch.** With two, the last one in the file wins — file
  order deciding the value, right in the blind spot the anti-overlap rule left open when it
  excluded wildcard branches *"because they overlap by definition."* `bloqueada` (blocked)
  norms are excluded from this: their branches **are** the conflicting candidates.

The only one of these that might require a change on your side is the first one — and if it
fails, you had a bug there.

#### Forcing via PRECAUTION, and a claim that does not claim (v0.8.0)

Two gaps that turned up while migrating real safety rules.

**`strength: precautorio` (precautionary).** Up to here, a norm either was binding
(`vinculante`) or was conditional (`condicional`), and *"nothing binding with weak
certainty"* stopped that when the evidence was thin. That is usually right. But it leaves out
a case that actually exists:

> A **precautionary** veto is binding *precisely because* the evidence is weak. It is not
> binding because we know it causes harm: it is binding because **we do not know it is
> safe**.

With only two values, rules like that had to be written as `condicional` while the code
enforced them without exception — the registry misdescribing what the system does, and in
safety of all places. Now they can be declared as such, in exchange for saying **what they
protect against**:

```yaml
strength: precautorio
certainty: baja
precaution: >
  Impacto excéntrico alto sobre un tendón ya cargado por carrera y déficit.
  No hay evidencia de que sea seguro a esta densidad; el veto no espera a tenerla.
```

So that this cannot become a back door around the rule above, `precautorio` **requires**
that field and **rejects strong certainty**: if the evidence supports the rule outright, it
is `vinculante`, and saying so is more informative. And `strength` becomes a closed
vocabulary — until now it was only ever compared against the literal string
`"vinculante"`, so a typo like `vinculnte` silently downgraded a binding norm to a mere
suggestion.

Consumers should not know the vocabulary at all: use **`norm.is_binding`**. Every
`if strength == "vinculante"` written before v0.8.0 stopped being correct once `precautorio`
appeared, and it fails **in the wrong direction** — treating a safety veto as a suggestion.

**A `sin_respaldo` (unsupported) piece of evidence is rejected where it lives.** It used to
be accepted and blow up later, in whichever norm cited it, blaming the norm. And there was no
way out: a citation cannot declare itself `sin_respaldo`, and declaring anything stronger
breaks the certainty rule. The entry was unusable by construction, and nothing said so. If a
number has no source, it belongs on the NORM itself (`certainty: sin_respaldo` +
`provenance_note`), with no evidence entry at all.

## What else lives in this repo

### And what else lives in this repo, because holding it up required it

An external-knowledge registry is worth nothing if no one checks that it still tells the
truth. So this repository also holds **two pieces that are not the library itself**, and
that govern the seven acceptance boards of a five-project household:

- **`scripts/ronda_de_tableros.py`** — the round (`ronda`). Every morning it runs the
  acceptance board for **each of the seven repositories and working trees**, each in its own
  separate process with its own interpreter, so that one board blowing up does not take the
  other six down with it. It leaves a human-readable report, a machine-readable one, and
  thirty rounds of history. **It warns on a CHANGE of state, not every day**: a warning that
  repeats identically gets learned as noise, and that had already happened here (nineteen
  identical warnings in a row). Its exit code says whether **the round** ran, not whether the
  boards are green — if it exited with an error for every red board, the task would show up
  failing every single morning, and its result would stop meaning anything.
- **`scripts/aceptaciones/censo_de_guardianes.py`** — the census (`censo`). It enumerates
  everything that starts on its own on this machine — hooks, scheduled tasks, pre-commits,
  boards — and requires each one to declare **what breaks if it dies**, with a minimum
  length, because below that there is no room left for a real consequence. The list **is
  derived from the live sources**, it is not kept by hand: whoever forgets to look is the
  same person who forgot to write it down, so installing a new task turns the census red on
  its own.

Both exist because of the same failure, and it has a date: **something that used to run on
its own stopped running, and no one noticed for 41 days.** That is where the rule they share
with this package's watchdog comes from: *a mechanism that only works if someone remembers to
look at it is not a mechanism.*

## The saboteur

### The saboteur — a checker that cannot go red is decorative

It takes each **wiring** piece of `scripts/aceptacion.py`, flips its `return False` — leaving it
physically unable to return a negative verdict — and runs the whole suite. If nothing protests,
that piece is watched by nothing, and every checker hanging off it is decorative. It always
restores the board in a `finally`, and checks the restore against a hash before moving on.

It exists because six static measures of what the harness actually tested — naming, `except`
shape, `grep` — were tried the same day, and the docstring says why none of them was trusted:

> "The six measurements all came back **false**, and all six were plausible — round numbers
> with real names next to them."

Its first run:

```
_delega                7 comprobadores    694 passed   <- CIEGO
_fabrica_bug          12 comprobadores      2 failed
_fabrica_inv           9 comprobadores      1 failed
canario_de_los_hooks   1 comprobador        5 failed
guardia_de_commit      1 comprobador        3 failed
revista_de_runtimes    1 comprobador      694 passed   <- CIEGO
```

Eight checkers were hanging off two pieces nobody was watching, and no static measure had seen
it.

- [`scripts/aceptaciones/sabotaje_del_cableado.py`](scripts/aceptaciones/sabotaje_del_cableado.py)
- [`tests/test_sabotaje_del_cableado.py`](tests/test_sabotaje_del_cableado.py)

## Migrating, version by version

### Migrating

**From v0.13.0 to v0.14.0** — the YAML **needs no changes**: with no per-branch fields, each
branch inherits the norm's certainty and everything means the same thing it always did. Two
things that can actually bite:

1. The certainty rule is now checked **per branch**, so it can reject a norm that used to
   load: one whose thin branch travelled under the certainty of its sibling's evidence. This
   is not collateral damage — it is a real inflation that nobody could see before. Measured
   at the first tenant: **1 norm out of 74**, and it was `vigente` (active) and resolving in
   production.
2. `Resolution.certainty` is now the **branch's own**. For a norm that does not use the new
   fields, it is identical; if you adopt per-branch provenance, it changes on purpose — up
   for the backed branch, down for the one that is not.

**From v0.7.0 to v0.8.0** — two things. (1) If your `evidence.yaml` has entries at the lowest
certainty on your scale, delete them: they were never citable. (2) Search your code for
`strength ==` and replace it with `norm.is_binding`, or `precautorio` will slip right past it
as if it were not binding.

**From v0.6.0 to v0.7.0** — check your CALLS: `resolve()` no longer accepts kwargs that are
not declared dimensions. If any call fails now, you had a typo there that used to fall
through to the wildcard.

**From v0.5.0 to v0.6.0** — nothing to do. R15 is opt-in: without declaring your evidence
fields in `schema.yaml`, it checks nothing.

**From v0.4.0 to v0.5.0** — nothing to do. R14 only rejects statuses and pointers that were
already broken.

**From v0.3.0 to v0.4.0** — nothing to do. R13 only rejects keys that were already being
ignored.

**From v0.2.0 to v0.3.0** — nothing to do. R12 only rejects ranges that were already wrong.

**From v0.1.0 to v0.2.0** — one line in `schema.yaml`. If the registry does not start, the
message says what is missing:

```yaml
subject_dimensions: [las, claves, de, tus, when]
```

If declaring them makes you discover that one of them is actually the name of another norm,
that **was** the bug: resolve the two separately, and compose the result in your own code.
