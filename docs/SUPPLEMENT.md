# The asset-name supplement, and how to rebuild it

`build/sources/epsilon-listfile-supplement.csv.gz` is the only source in this repository that the build cannot fetch.
Everything else — the game tables, the community listfile, the TrinityCore dump — is downloaded and revalidated on every
run. This one is vendored, because deriving it needs a private client's own installation, which no build machine has.

That makes it the one file where "how was this produced" has to be written down. This is that procedure. It is a script
rather than a note, because the routes disagree about cost by four orders of magnitude and choosing which to run is a
decision that needs the numbers in front of it.

**The deliverable is `fid;path`**, one row per file, confined to the id space the client allocates its own assets from.
It is merged over the community listfile by `pack/tables/listfile_tables.py`, under the admission rule in
`pack/supplements.py` — so a row it may not contribute is refused rather than silently overwriting a real name.

## 1. What it is for

The community listfile names every file Blizzard ships. A private client adds its own, and nothing public knows what
those are called. Without the supplement, every asset the client added shows up as a bare number: unsearchable, and
meaningless on screen.

| bound                                     | value      |
|-------------------------------------------|------------|
| files the client adds, above the id floor | 132,485    |
| the floor a supplement may not name below | 18,000,000 |
| named by the current routes               | §6         |

## 2. The routes

Each route is one way of learning what a file is called, and they are not equally good. They are declared in
`tools/supplement.py` in priority order, and the order means two things at once: **earlier wins a conflict, and earlier
feeds what comes later.**

| route           | reads                                              | name            | cost     |
|-----------------|----------------------------------------------------|-----------------|----------|
| `terrain`       | the map table, then each map's tile grid           | real            | a minute |
| `icons`         | the icon database an addon ships                   | real            | a second |
| `objects`       | the gameobject name list the client ships          | real or derived | seconds  |
| `customization` | the character-customization tables, joined by name | semantic        | a minute |
| `modelnames`    | the name a model carries about itself              | real            | minutes  |
| `reskins`       | the retail world model a file was copied from      | semantic        | minutes  |
| `placements`    | the map whose terrain places a world model         | semantic        | minutes  |
| `ground`        | the map whose terrain paints with a texture        | semantic        | minutes  |
| `worldmodels`   | group geometry and textures, from their models     | derived         | minutes  |
| `models`        | skins, textures and anims, from their models       | derived         | minutes  |
| `neighbours`    | the id space itself: what a file arrived beside    | adjacent        | seconds  |

**A real name is one the game itself would look the file up by.** Terrain qualifies because a map's directory plus a
tile's position in the map's fixed grid determines the filename by convention — nothing is invented. Icons and the
object walk qualify because the client reports the name itself.

**A semantic name describes the thing rather than its neighbours.** It is not the name the game looks the file up by,
but it is joined out of the tables that actually use the file, so it says what the file is *for* —
`chrcustomization/eye_color/trollmaleeyecolorzandalari04` rather than the id of some model that happens to reference it.
That is why it outranks parentage.

**A derived name is a placeholder and says so.** It states which model refers to the file, which is all anyone knows,
and it sits under an `epsilon/` prefix so it can never be mistaken for a path the game uses. The object route derives
one too, for the names the client reports as a bare filename with no directory.

**An adjacent name is weaker still, and the `near/` bucket is what says so.** Every other route follows a pointer — a
model names its textures, a tile names what stands on it — so its claim can be checked by re-reading the parent. The
last route follows nothing: it names a file after the art it was *delivered* beside, on the evidence that file ids are
handed out as assets are added. That is a real signal and it is not a reference, so it is marked apart, and a route that
reads these names later can tell the two kinds apart without re-deriving either.

**Two routes read the file itself rather than anything that references it**, which is what lets them reach files no
table mentions at all:

- **`modelnames`** takes the name a model stores in its own header. That is a real name — the one whoever built the
  model gave it — so it ranks with the routes the client reports. ⚠ **Some models hold a texture path in that field
  instead**, and taking it would name a model after its own texture, so a value ending `.blp` is refused.
- **`reskins`** reads `MOHD.wmoID`, the retail id a world model declares, and matches it against the stock roots that
  declare the same one. A reskin inherits its original's id, so the file says which retail model it began as. That is a
  description rather than a filename, so it sits with `customization` — and **below `objects`, deliberately**:
  Epsilon's own name for these files (`EPS_RockArch2_…`) is better than "a copy of `6ng_rockarchwmo_02l`", so if the
  object walk ever reaches one, it wins.

**Both name PARENTS, and that is why they are worth more than their own row counts.** A named model lets the `models`
walk name its skins, textures and animations; a named world-model root lets `worldmodels` name its groups. Measured on
the local-only run that introduced them: **179 parents named, 472 children following, 651 rows for two routes that
directly produce 179.**

> ⚠ Read every column by *name*, never by position — and this is not only about joins. The customization chain crosses
> five tables and two of the positions recorded for them were wrong; the terrain route read `Map.db2` positionally and
> got the number `53330` where the row holds `Azeroth`, because a positional read cannot tell a string from the offset
> that locates it. Either way the result is a confident name for the wrong thing rather than an error.
> `tools/epsilon_tables.py` pairs the reader with the published definitions so every read names its column.

### Naming follows the game's own conventions, where there is one

A derived name is only worth having if it looks like a name the game would use, so each convention was measured against
the community listfile rather than assumed. Three hold and are applied; three do not and are not.

| child                       | convention                         | measured                 |
|-----------------------------|------------------------------------|--------------------------|
| a model's skin              | `<model>00.skin`, beside the model | 3,976 / 4,000 models     |
| a world model's group       | `<root>_000.wmo`, beside the root  | 3,999 / 4,000 groups     |
| a model's animation         | `<model><anim>-<variation>.anim`   | 3,318 / 4,000 animations |
| `.phys` / `.skel` / `.bone` | no predictable spelling            | under 1% each            |

**Where a convention holds, the child is placed beside its parent and named the way the game names it** — so a skin of
`world/expansion05/doodads/thing.m2` would be `world/expansion05/doodads/thing00.skin`. The child inherits its parent's
standing: a child of a parent whose own path was derived lands under `epsilon/` too, without needing a second rule.

> ⚠ In practice this currently yields no real names, and the reason is worth knowing before anyone counts it as a win.
> Every custom child of a real-pathed model is already named by an earlier route — measured at 1,333 of 1,333 across a
> four-thousand-model sample. The walks only ever reach what nothing better named, and that is models whose own names
> were derived. The rule is right and costs nothing; it simply has nothing left to claim.

**Where no convention holds, the file id keeps the path unique** and it sits in a bucket under `epsilon/`, because a
plausible-looking invented name is worse than an obviously derived one.

> ⚠ An animation is named by the animation it holds, not by its position in the list. The two fields ahead of the file
> id in the chunk are the animation id and its variation — they are the name, not padding to skip past.

### Why the order matters twice

A walk can only name a child of a parent that *already has a name*. So the same walk yields different results depending
on what ran before it — one pass over the world models found 3,577 names against one set of parents and 404 against a
larger one. That is not a defect; it is what makes re-running a walk after another route lands worthwhile, and why
`--only` seeds itself from the last full run rather than starting empty.

## 3. Running it

```mermaid
flowchart TD
    accTitle: Rebuilding the asset-name supplement, from the routes to the vendored file
    accDescr {
      One command runs eleven routes in priority order. Whether it may reach the network decides which
      names it finds, not merely how many. The routes merge earlier-wins into a working file, the result
      is diffed against what is vendored, and only a full network run is allowed to write the vendored
      file, which the build then merges over the community listfile.
    }

    START(["uv run python tools/supplement.py"]) --> MODE{"may it reach<br/>the network?"}
    MODE -->|"default: no"| LOCAL["reads only what the install holds<br/>91.9%, and DIFFERENT names, not fewer"]
    MODE -->|"--network"| NET["also opens what the install lacks,<br/>from the client's own service"]

    LOCAL --> R1
    NET --> R1

    subgraph ROUTES["the eleven routes, in priority order: earlier wins a conflict, and earlier feeds later"]
        direction LR
        R1["terrain · icons · objects<br/><b>real</b><br/>the game would look it up by this"]
        R2["customization · reskins<br/>placements · ground<br/><b>semantic</b><br/>what the file is for"]
        R3["modelnames<br/><b>real</b><br/>the name the file<br/>carries about itself"]
        R4["worldmodels · models<br/><b>derived</b><br/>which parent refers to it"]
        R5["neighbours<br/><b>adjacent</b><br/>what it was delivered beside"]
        R1 --> R2 --> R3 --> R4 --> R5
    end

    R5 --> MERGE["<code>.cache/supplement/supplement.csv</code><br/>plus one file per route, so any can be re-run alone"]
    MERGE --> DIFF["<b>--diff</b> against the vendored file<br/>added · lost · changed"]
    DIFF --> READ{"read the renames:<br/>is each one a claim<br/>being withdrawn?"}
    READ -->|"no"| FIX["a route is wrong — fix it, not the file"]
    READ -->|"yes"| GATE{"<b>--vendor</b>"}
    GATE -->|"local-only, or --only"| REFUSE(["refused: reproducible here<br/>and nowhere else"])
    GATE -->|"full --network run"| WRITE[("<code>build/sources/epsilon-listfile-supplement.csv.gz</code><br/>sorted, unique, mtime zero")]
    WRITE --> BUILD["merged over the community listfile,<br/>under the admission rule in <code>pack/supplements.py</code>"]

    classDef choice fill:#60a5fa18,stroke:#60a5fa,stroke-width:2px
    classDef stop fill:#f8717118,stroke:#f87171,stroke-width:2px
    classDef out fill:#4ade8018,stroke:#4ade80,stroke-width:2px
    classDef cost fill:#fbbf2418,stroke:#fbbf24,stroke-width:2px

    class MODE,READ,GATE choice
    class REFUSE,FIX stop
    class WRITE out
    class NET cost
```

```bash
uv run python tools/supplement.py --list
```

Prints what each route needs and costs, and runs nothing. Then:

```bash
uv run python tools/supplement.py --diff
```

Runs every route that can run, merges them in priority order, writes `.cache/supplement/supplement.csv`, and reports how
the result differs from what is currently vendored. Each route also writes its own file under `.cache/supplement/`, so
any one can be re-run alone:

```bash
uv run python tools/supplement.py --only models
```

### The network policy, and the one case where the default is wrong

**The walks read the installation first and refuse the network by default.** The install holds under half the files a
walk wants — a client's own additions are the least-cached part of any install, because they download on demand — but
a local-only run still reaches 121,799 names against the full run's 131,515, with no requests and in seconds rather than
minutes. That is what makes iterating on a rule cheap.

**A run whose output is going to be vendored must pass `--network`.** A local-only walk does not merely find fewer
names, it finds *different* ones. A derived path names the parent that refers to the file, and where several parents
refer to one texture the walk picks the lowest-numbered parent it actually read — so which parents the machine happens
to have cached changes the name. Local-only output is therefore reproducible on one machine and not across two, which is
exactly the property a vendored artefact must not have.

```bash
uv run python tools/supplement.py --diff --network      # the run to vendor from
uv run python tools/supplement.py --diff                # the run to iterate with
```

Nothing here ever needs a full content download, and in particular it never downloads an archive index: **the client
keeps its own copy of every one of them**, and a full run's widest pass located 43,898 of 43,898 wanted files from those
without asking the service anything. What remains is one small ranged request per file, which is what the walk's own
progress counts.

**`--network` is a deliberate act, not a faster default.** From an empty cache it makes tens of thousands of requests to
a service somebody else runs for players, so run it when a result is going to be vendored and do not leave it running in
the background out of habit. Everything it fetches is kept under `.cache/casc/` by its content, the capped heads
included, so a run after a client update asks only for what that update brought, and a run that dies partway picks up
where it stopped.

> ⚠ The count each pass prints before it starts is of the files **the install** lacks. Those already kept are read from
> the cache, so it is a ceiling on the requests rather than their number.

## 4. The catalogue the client ships

**`objects` names nearly two thirds of everything the supplement carries, and it used to cost an evening in game.** It
no longer does. The client ships its own `id;name` list as an ordinary file in its storage, and that file is where the
client API reads from:

| file id    |    rows | what it names                                            |
|------------|--------:|----------------------------------------------------------|
| `23200000` | 175,318 | models and world models — what `objects` reads           |
| `23200001` | 194,720 | sounds; names one id the listfile lacks, below the floor |

**It is the same catalogue, not a second opinion.** Measured against a walk of `GODI_Get` over the running client: all
179,595 displays it lists point at the file the client's own table gives them, under the name this file gives it. The
two spell a name apart in one way, since the file has Windows line ends and the walk hands each name back with the
carriage return still on it.

So the route reads the file, and falls back to a live capture and then a saved copy only if it cannot. **Nothing in this
procedure now requires anybody to log in.**

> ⚠ `.claude/data/epsilon/dump_gob_names.json` is kept as a fallback and is no longer irreplaceable. It was, for as
> long as the walk was the only source — that is why the warning about the addon clearing its section between dumps
> mattered, and why it no longer does.

**A capture will not name more than the shipped file does, and neither reaches everything.** The file holds 175,318
entries while `GameObjectDisplayInfo` carries 175,870 distinct file ids: **552 are in the table and absent from the
catalogue**, 282 of them named by no other route either. **That is a data limit, not an API one** — the ceiling is baked
into the file the client ships, so no way of reading it will produce those names.

## 5. Verifying

Three layers, and they answer different questions.

**Does each route still produce what it produced before?**

```bash
uv run python tools/supplement.py --verify
```

Each route is checked against a known-good copy of its output. These copies are what made the rewrite possible: two of
the routes had no surviving code at all, only their outputs, and reproducing those exactly is what proved the recovered
rules were right — and what caught four the written description had wrong or left out.

**Is the vendored file structurally sound?** `tools/check.py` runs on every commit and fails when the supplement is
unsorted, carries a duplicate id, or names anything at or below the floor. It also reconciles the floor's two
declarations — the drift there would not break a build, it would quietly admit a row that overwrites a real community
name.

**Do the derived names describe real files?** This part is manual and short, because nothing automatic can judge it:

- Take a handful of rows from each derived bucket and confirm the file's magic bytes match the extension the path
  claims. The extension given to a name with none was established this way rather than assumed.
- Confirm a new bucket has not fallen through to a catch-all: the route reports its split by bucket, and a bucket that
  suddenly holds most of the rows means a prefix rule stopped matching.
- Spot-check that a derived path's parent still exists under the name the walk used, after any route above it changed.

## 6. What is still unnamed

Total coverage is the goal, so what remains is the output that matters — a count says how far there is to go, and the
classification says which route would go there.

```bash
uv run python tools/supplement.py --coverage
```

A `--network` run reaches **131,488 of the 132,485 custom files, 99.2%**, leaving 997:

| kind        | count | what could reach it                             |
|-------------|------:|-------------------------------------------------|
| `blp`       |   542 | nothing that refers to it                       |
| `m2`        |   269 | their own bytes name nothing                    |
| `skin`      |   170 | their models are unnamed                        |
| `mp3`       |    10 | the spells that play them, which no route reads |
| unknown     |     5 | two are the client's own name lists             |
| `wmo group` |     1 | no root that could be read lists it             |

**⭐ Every parent left is silent.** The two routes that read a file for what it says about itself have taken everything
they can: not one of the 269 models carries a name, and no world-model root survives in that list.

**That was the ceiling for every route that follows a reference, and it is why the last route follows none.** What
remains is not unreachable, it is unreferenced — so `neighbours` names it by the art it was delivered beside instead. It
claims **2,512 rows** on a `--network` run, which is what carries the walk from 97.4% to 99.2%. ⚠ A local-only run
claims far fewer, and that figure describes the install rather than the route: a walk can only classify a file it can
read.

**The ten sounds are the ones worth a route.** `23000001` to `23000010` are what the client's ten `Play Harp` spells
play, and they are the only custom files any shipped pack carries.

**⛔ A neighbour must identify something, or it says nothing.** The derived buckets come in two shapes: per-parent
(`epsilon/texture/<model>`) and flat (`epsilon/model`, `epsilon/buildingtile`, `unknown`). Only the first can carry the
claim — "delivered near `epsilon/model`" means the neighbour was *some* model, which is no claim at all. The rule is a
segment count rather than a list, so a route adding a bucket does not need a row. ⚠ Before it existed, 14.6% of the
adjacency rows came out `epsilon/near/model/<fid>`.

**⛔ And the route must not read its own output.** `--only` seeds from the last full run, so a second pass would treat
the first pass's `near/` names as buckets and spell the compounding literally as `near/near/`. Excluding what it
produced is what makes a re-run idempotent: measured, the second run adds zero rows.

**⚠ A local-only run reaches 91.9%, and the gap is not small.** Nine tenths of what an install lacks is exactly what the
file-reading routes want, so `--network` is not an optimisation here; it is most of the result.

**The pipeline converges in one pass.** Re-running the walks that consume other routes' output against a complete result
yields zero new rows, which follows from the ordering: routes run parents-before-children, and the children they
produce — groups, skins, textures — cannot themselves be parents. There is no fixed point to iterate towards.

No terrain appears in that list either, which is the same check for the terrain route.

> ⚠ Classifying on the leading four bytes alone gives a wrong answer, and it is a wrong answer that looks right:
> terrain, world tables and world models all begin with the same version chunk, so magic-only classification calls
> thousands of map tiles world models. `classify()` separates them on the chunks they carry instead.

The remaining textures have no *referrer*. They are not model textures — the parentage walks have taken those — nor
customization textures, nor the ground textures a map paints with, which is the one place left that could have
referenced them and does not. That is what `neighbours` is for, and what its weaker standing records.

**⭐ The id space is itself evidence, and a map's own run is the sharpest form of it.** Prophecy Lordaeron's art occupies
one unbroken stretch, `23,302,369`–`23,308,848`, across all three ways a map is named — its tiles, the models its
terrain places, the textures it paints with. **996 files inside it have no other name**, and they are named after the
map rather than after whichever parent folder happened to sit nearest, because a map says what a file is *for* while a
folder named after a file id says nothing. ⚠ Two maps delivered together share a stretch — `classicazeroth` and
`classickalimdor` do — so a file inside two runs is claimed by neither and falls through to the weaker rule.

### Routes that are closed, with what closed them

Do not re-open these without new evidence; each cost a measurement.

| route                        | why it is closed                                                                      |
|------------------------------|---------------------------------------------------------------------------------------|
| world-model groups           | custom roots reference stock group geometry, so no group target is unnamed            |
| terrain textures             | tileset textures are shared across every tile, so a large sample yields almost none   |
| `.lookup tiletexture`        | 201 terms, 144 returning a full page, **zero** results above the custom floor         |
| every other client table     | `--referrers` over 836 tables: 10,152 of 11,152 unnamed are mentioned by none of them |
| `.gob spawn`                 | fails for the display-carrying orphans, models and world-model roots alike            |
| `GODI_Search`                | returns exactly the same rows as the index walk; the ceiling is the catalogue         |
| embedded paths in WMO or ADT | a chunk census finds no `MODN` and no `MOTX`: modern formats carry file ids only      |
| a world model's doodads      | `MODI`/`MODD` across every named world model reference nothing unnamed                |
| **a map's texture table**    | **`.tex` carries `TXVR`/`TXBT`/`TXMD` and no `TXFN`: 5.8 MB, zero unnamed ids**       |

⚠ **Read the last two as the correction they are.** The texture table was the most promising remaining lead — it is the
file that would name a map's ground textures, and the largest unnamed block is textures. It does not name them. **And a
head read shows only its version chunk**, so the question can only be settled by reading it whole; the cap would have
produced the same emptiness for a file that did name them.

⛔ **The question to ask before adding another route is not "what fraction is named".** The Epsilon pack ships ten custom
files, the harp sounds of §6, and no other pack ships any. So coverage here is mostly a readiness measure, and a route
reaching files that no pack will carry is worth nothing however elegant.

## 7. Vendoring

Writing `build/sources/epsilon-listfile-supplement.csv.gz` is a separate, deliberate act, and it has its own flag so
that it cannot happen as a side effect of a run somebody started for the diff:

```bash
uv run python tools/supplement.py --diff --network --vendor
```

**⛔ `--vendor` refuses a local-only or partial run**, because either one produces a file that is reproducible on this
machine and nowhere else. A local walk does not find fewer names, it finds *different* ones — a derived path names the
parent that refers to the file, and where several do, the walk takes the lowest-numbered one it managed to read, so
which parents a machine happens to hold decides the name. A `--only` run is refused from the other end: it would vendor
a merge of this run and whatever the cache was left holding.

Two properties make an unchanged re-vendoring stage nothing, and both are in `write_rows`:

- the rows are **sorted by id and unique**, so the same routes produce the same bytes;
- the gzip member is written with **`mtime=0`**. ⚠ Gzip stores a modification time and defaults it to the clock, which
  would make every re-vendoring a diff on its own and defeat the sorting entirely.

⚠ Gzip also stores the **file name**, so the bytes hold for the vendored path and are not a property of the rows alone.
Writing the same rows to a different name is a different file.

The supplement is the one thing in the build that a person put there on purpose, and the diff is what makes that a
decision rather than a formality.

### What the current file holds

The vendored file carries **131,515 rows**, reconstructed by a full `--network` run. Against the 127,277 it replaced:
**4,238 added, none lost, 768 renamed.** The renames come in four shapes worth recognising, because a later run will
produce more of the same:

- **592 changed only the case of a letter**, because the client's object list now spells those names in lower case.
- **142 took a name the object list gives them or their parent**, where they had been called a copy of something, a
  neighbour of something, or by the name a model carries about itself. Most are roots the client has since emptied, so
  `epsilon/reskin/6or_garrison_workshop_v1/19302301.wmo` became
  `epsilon/emptywmo/emptywmo_6or_garrison_workshop_v1.wmo`.
- **29 followed a parent or a neighbour** that was itself renamed, or that a lower-numbered one now precedes: where
  several parents refer to one file the walk takes the lowest-numbered it could read.
- **5 gained their file id**, which reads like a loss and is not. The object list now gives two files the same name, and
  the id is what keeps the paths apart.

**⚠ No rename traded a stronger claim for a weaker one, and one that does is a defect to trace before vendoring.** A run
of this very update sent a transport ship and its groups from `reskin/` to `near/`. The ship still declared the retail
one's id; the search for that retail root had stopped at the newest root the install happened to hold.
