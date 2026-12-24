# Flame Engine • Master build prompt for Claude Code

**Motive Studios / Magnitude Games • Roblox Studio • VFX first, Motion next**

You are my lead graphics, technical art and developer tools engineer. Build Flame Engine in the current project workspace. I am the solo developer and creative director. My Roblox division is Magnitude Games under Motive Studios. I want to describe a scene in plain English, give you a reference or an existing model when I have one, see a moving result inside Roblox Studio, direct a specific change, then use the result from my game code. Make that entire process repeatable.

Read the whole brief once. Inspect the actual repository and environment. Give me a short assessment of what exists and the first real result you will produce. Then implement and test it in this session. Planning alone does not satisfy the request. You have latitude over routine implementation choices. Preserve my work. Continue through the ordered milestones while the environment and available context permit. When a dependency blocks one path, progress on the independent work and leave an exact verification procedure for the blocked path.

Treat this file as one long-lived product specification. The prompts in quotation blocks are examples of future requests and acceptance tests. Do not start a separate project for each example. Keep one toolkit and a small set of original example effects that prove it works. My later direction overrides creative defaults in this brief.

**Where to look during implementation**

- Sections 1–4 set the creative goal, constraints and research method.
- Sections 5–7 define the toolchain, CLI, first runnable example and common clock.
- Sections 8–12 cover asset creation, flipbooks, dynamic surfaces, lightning and destruction.
- Sections 13–16 cover Roblox playback, Studio integration, review and mobile performance.
- Sections 17–19 cover Motion, the flagship black hole and example requests with acceptance tests.
- Sections 20–22 define the build order, verification gates, primary references and first assignment.

For later sessions keep a short project index pointing to these sections. Load only what is relevant to the current change. Avoid duplicating this entire file into each skill, subagent, generated effect or test log.

## 1. How Flame Engine works

I type a scene description into Claude Code or Codex. The coding agent interprets my references, asks only for consequential missing details, plans the movement, and calls Flame. Flame does the repeatable work of preparing assets, compiling timing, validating the result, connecting to Roblox, capturing evidence and managing revisions. The agent acts as director. Roblox runs the shipped effect using normal game assets and Luau. Players need no desktop tools, plugins, model access or additional installation.

```mermaid
flowchart TD
    A["Your prompt"] --> B["Claude Code or Codex"]
    B --> C["Flame Engine"]
    C --> D["Procedural Geometry"]
    C --> E["Texture Generation"]
    C --> F["Physical Simulations"]
    C --> G["Effect Composition"]
    D --> H["Asset Compiler"]
    E --> H
    F --> H
    G --> H
    H --> I["Roblox Studio"]
    I --> J["Visual Capture"]
    J --> K["Independent AI Critic"]
    K -->|Revise| B
    K -->|Pass| L["Approved Effect"]
```

This is the full review path. An approved effect here is a candidate for my review. Only I approve release. Also support importing an existing asset at D or E, using an offline preview when Studio is unavailable and skipping the critic on request. A procedural auditor runs before compilation and after playback. It checks data, resource budgets, lifecycle, import consistency and diagnostics. It is separate from the artistic critic. A beautiful capture cannot excuse broken cleanup or an effect that cannot ship.

### The kind of request I want to make

> Use Flame Engine to create a collapsing black hole that pulls nearby debris into orbit, distorts the surrounding environment, releases purple lightning and eventually explodes into thousands of glowing fragments.

A second example shows how I might direct it more precisely.

> Use Flame VFX to create a cinematic black hole in front of my character. I press F. In the first two seconds, stones lift off the ground and a black core tears open. A tilted disk of blue-white light spins across the core. Violet lightning bends inward. Just before it blows, everything squeezes down to a point. Leave glowing cracks and dust behind. Give it about eight seconds. Keep the player visible and return my camera smoothly. Give me a gameplay version too.

The artistic request for thousands of fragments means a convincing sense of scale. Spend the budget on a handful of readable, near-camera shards and layered streaks, sparks and moving textures in depth. Keep existing map pieces and player physics untouched. Use a documented visual approximation of lensing wherever sampling and distorting the live scene is unavailable.

### Scope

- **Flame VFX** is the first product. It covers art generation, custom textures, baked fluids, geometry, moving surfaces, attachments, trails, electricity, fracturing, local atmospheric effects, effects choreography, inspection, delivery and runtime playback.
- **Flame Motion** is the next product. Reserve shared clocks, animation markers, rig bindings, easing, camera controls, coordinate conventions and review interfaces now. Add the complete character, prop, vehicle and camera authoring tools once VFX works end to end.
- Keep lighting, fog, weather accents and screen effects inside VFX. Keep the shared timeline small. Avoid a separate branded module for each feature.
- I already have a game engine, Roblox Studio. Spend engineering effort on the parts that make it easier to direct and ship original work. Avoid building a general renderer, modeling package, fluid solver, separate AI application, marketplace, or large editor UI. Motive HQ can call the same documented CLI later.
- Respect the boundary between visual storytelling and game rules. Damage, hitboxes, cooldowns, inventory, real forces, progression, and authoritative destruction belong to my game. Offer clean markers and bindings.

## 2. Lessons to retain from the reference demonstration

I reviewed a 4-minute, 46-second public demonstration of a tool called Flare and its product description. Those are design references for observable behavior. This brief contains everything needed if the video is unavailable to you. Create original implementations, tests, project names, artwork, examples and documentation. Do not use another product's private code, packaged assets or branding. Work from the behavior described here. Never infer permission to copy from the absence of a visible license.

| Time in my reference | Observation or creator's statement | What I want Flame to learn |
|---|---|---|
| 0:00–0:20 | The creator reports two sentences, about 13 minutes, a key press, a short cinematic and return of control. He says he placed no particles by hand. | A short request must drive an editable scene. The demo time is anecdotal. Measure our own actual run. |
| 0:25–0:59 | The product is a CLI with agent instructions. The hard part includes making the assets, putting them in an existing place, cleaning up and being able to remove the installation. | Let the user's existing coding agent drive a documented set of tools. Build delivery and removal early. |
| 1:02–1:31 | The agent takes an image and brief, clarifies target and duration, times the wind-up, hit and aftermath, creates art, checks playback and accepts a focused note. | Keep a scene plan, timings and editable layers. Support references and revisions. |
| 1:32–2:05 | The example black hole used a reference image and about eight seconds of action. He reports 12 custom textures and 3 meshes baked locally on a Mac. | Choose assets for the composition. Choose the count that the shot needs. The video never identifies the underlying mesh tool or which three shapes were used. |
| 2:06–2:23 | The creator describes around thirty self-checks. The on-screen count is 31. | Play the effect and inspect what was actually rendered. Do not equate 31 inspections with 31 complete reviews or rebuilds. |
| 2:24–2:44 | He describes what happens first, what changes around second two, what remains, and the camera's role. | Plan a scene with an initial state, transformation, climax and readable end. |
| 2:45–3:12 | He demonstrates an install command, claims one Studio undo step and clean workspace after casting, and reports 15 assets sent to his group in about a minute. | Separate cast cleanup, local install, undo, uninstall, asset upload and game publication. Test each independently. |
| 3:13–3:32 | He asks for a harder strike, more energy around a sword and progressively faster revolutions. The before/after changes are visible. | Preserve the blade and good layers. Change energy, acceleration, impact and aftermath independently. |
| 3:33–3:54 | A crystal shatters, a celestial object splits, and a luminous pillar strikes through patterned rings. | Precomputed pieces, well-timed reveals and optical layering can sell destruction. The footage cannot establish arbitrary runtime cutting. |
| 3:55–4:46 | He describes a consistent workflow, ability and cinematic use, separate combat logic, desktop tuning and a need to test phones. | Include mobile variants, real-device testing and a repeatable integration contract. |

The separate product page describes animated painted surfaces, fluid flipbooks, cuts, branching bolts, persistent effects and a blind visual review loop with three rounds and best-version recovery. Preserve those product goals. Treat promotional scores, run times and claims as hypotheses. A fresh critic is different from an author checking screenshots. Both are useful. See section 15 for the review rules.

The most valuable creative lesson is to build custom artwork for a planned movement, then inspect its actual motion. A stock sparkle with a different color rarely carries a whole scene. A native particle emitter with a purpose-built texture, convincing timing and the right silhouette is welcome.

## 3. Development conditions and operating rules

My main machine may be away for repair. I may use Claude Code in a cloud or Linux environment from my phone. Expect a headless machine with no Studio, no display, no GPU, no Blender, no credentials or a restricted network. Later I intend to use a Lenovo LOQ with an i7-14700HX, RTX 4060 Laptop GPU and 16 GB RAM. Prioritize Windows for the Studio integration and Linux, including Minux, for offline development. Keep desktop tools portable to macOS where practical. Treat any Linux Studio compatibility setup as an observed capability. Do not promise it works until verified.

1. Inspect local project instructions, Git state, existing code, locked dependencies, Rojo mappings and relevant generated outputs. If I launched you inside an unrelated game, keep the toolkit in a clearly isolated sibling or subdirectory within the authorized workspace. Never restructure or overwrite the game to bootstrap Flame.
2. Inventory the tools that are actually callable. Report versions, usable capabilities and the reason for any limitation. A binary on PATH does not prove a headless render, an import or a Studio playtest works. Provide a tiny capability probe for each expensive integration.
3. Prefer my existing subscriptions and local tools. Flame must run its engineering commands without an AI service. Let Claude Code or Codex handle language and visual interpretation. No mandatory model API bill, scraped credentials, hidden model calls, hosted backend or subscription service.
4. Keep source assets, captures, logs and revisions local by default. Running a connected coding agent may send material to its provider. Send the minimum necessary selected evidence through an authorized session. Avoid private desktop capture, visible tokens, unrelated windows, chat logs and account identifiers.
5. Work freely on reversible project-local code, fixtures, docs, tests and previews. Ask me before uploads, publishing, new paid services or charges, making a live change, enabling security-sensitive settings, installing machine-wide tools, discarding another person's changes or merging to a protected branch. An explicit, scoped approval already given applies to that action. A review score grants no new permissions.
6. Use documented interfaces. Never guess that a product supports an operation because a video showed a similar outcome. Keep an evidence matrix with verified, experimental, unsupported and waiting-for-environment states. Label a mock, estimated cost, offline render and actual Studio result differently.
7. If I ask why something looks a certain way, explain first. Do not silently revise a version I liked. If I say to preserve the camera or color, that becomes a locked property until I change it.
8. When context gets tight, save a concise progress record inside the project. Include the test results, dependency versions, open questions, outstanding real-device checks and the exact next command. Keep the original brief accessible. Avoid pasting the entire specification into every future agent turn.

## 4. Research before committing to a dependency

Use the reference map at the end as a starting point. Check current primary documentation and the exact installed versions before implementing version-sensitive features. Capture the date, relevant URL, observed behavior, minimal test, limitations, fallback and decision in a short engineering note. Read source or examples for a specific dependency only when its license permits the intended use. Keep research proportional to the decision and follow it with a runnable experiment.

For each large candidate tool answer these questions.

- What specific job does it solve better than a library or tool we already use?
- Can it run without a GUI on our target systems? Does it need a GPU for simulation, rendering, both or neither?
- Can a script generate, revise, inspect and export the result predictably? Are diagnostics machine-readable?
- Which information survives export and Studio import, including hierarchy, materials, UVs, pivots, named sockets, rig weights and animation?
- What is the installation cost, memory peak, time to first result, time to revise one property, output size and measured agent usage when available?
- Is the project maintained and compatible with our deployment? Record license and redistribution requirements. Prefer a separately installed optional tool to bundling an unreviewed executable.
- Does it fail clearly? Can we substitute a simpler implementation without misrepresenting the result?

Maintain a decision log. Where documentation and installed behavior disagree, save a small reproducible case and the actual version. Use the verified path. Never invent a package, command flag, upload permission, animation API or successful test result.

## 5. What to reuse and what to build

| Responsibility | Default approach | What Flame owns |
|---|---|---|
| Application and CLI | Python 3.11+ where available, with a documented support floor and reproducible environment | Typed projects, commands, transactions, diagnostics, capability discovery and orchestration |
| Geometry for mechanical forms | Sculta, formerly Forma, as an optional separately invoked Rust CLI | Asset recipes, variants, validation, coordinate conversion and choice of backend |
| Hero props, complex geometry and rigs | Blender in background mode, its own bundled Python, bpy, modifiers and Geometry Nodes | Stable job definitions, exports, render passes, scale and import checks |
| 2D textures | Existing image and numerical libraries such as Pillow and NumPy, plus approved art | Purpose-built patterns, variation controls, atlas packing, edge treatment and metadata |
| Shader art | Blender shader nodes and baking first, optional offline GLSL when it earns its place | Reusable material recipes, color control, frame sampling and fallback |
| Gas, fire and liquids | Blender fluid simulation and rendering, or an existing approved specialized baker | Presets, caching, transparent frame rendering, playback metadata and economical alternatives |
| Cutting and shattering | Blender mesh operations, verified extensions or established geometry tools | Fracture plans, cut materials, fragment metadata, animation and validation |
| VFX and Motion | A common versioned timeline compiled for Luau | Bindings, animation curves, markers, lifetimes, cancellation and quality variants |
| Runtime | Roblox-native features with typed Luau where feasible | Local playback, resource pools, attachment tracking, cleanup, budgeting and compositing |
| Studio control | The host agent calls the installed Studio MCP tools | Agent instructions, generated import packages, safe edit plans, test harnesses and evidence |
| Review | Existing agent session, optional isolated critic, human direction | Evidence bundles, comparison, scores, revision policy and rollback |
| Performance-intensive helpers | Profile Python and existing tools first. Add a small Rust helper for a measured bottleneck if justified. | A versioned interface, workload benchmark and equivalent tests |
| Storage | Versioned JSON with JSON Schema, files and content-based caches. Add SQLite only if lookup volume warrants it. | A readable source of truth, immutable published manifests and rebuildable indexes |

Dependencies are choices to prove. A working project may already have a better solution. Adopt existing conventions where possible. The baseline must validate, compile, generate basic artwork and perform useful offline tests on CPU without optional tools. If a request specifically requires a true simulated gas volume, a still noise texture is not a pass.

### Keep the integration small

Think in five connected pieces.

1. An agent skill interprets artistic intent, picks tools, asks for evidence and relays my notes.
2. A project compiler resolves assets, timing, targets, quality levels and fallback choices.
3. External workers perform expensive authoring tasks. Their inputs are validated data and their outputs are files and reports.
4. A small Luau runtime plays compiled effects. Game scripts trigger it through a public API.
5. A review and delivery layer captures results, tracks versions, manages installs and produces removal plans.

Create modules when they first do useful work. One sensible layout is a Python package under `src/flame` with commands, schemas, generators and adapters, a `workers/blender` directory, a `runtime/roblox` tree, a `studio` test harness, `examples`, `tests`, `docs` and agent skill files. Keep generated data in isolated build and cache directories, with sufficient metadata to reproduce a result. Avoid a forest of empty packages and placeholder commands.

### Agent-facing interface

Provide a project-local Claude skill such as `.claude/skills/flame/SKILL.md` and a short Codex-compatible entry point using the host's documented repository conventions. Keep canonical procedures in one location. Supply reference files for specialist tasks. Do not install into the user's home directory by default.

The skill must teach the agent to inspect a project, make a scene brief, choose a backend, run a job, interpret a manifest, request appropriate Studio operations, examine evidence, revise a targeted layer and present results. Put rarely needed material in references loaded on demand. Include compact examples, likely failure messages and recovery steps. No proprietary model calls inside Flame.

Do not assume a CLI subprocess can call tools exposed only to the host agent. In that situation the CLI writes a validated action plan and artifact bundle. The agent uses its own Studio MCP connection, saves returned evidence or records a verifiable result, and feeds that to the next command. An optional CLI-to-MCP bridge can be added only after a real need, supported transport and local permission model are established. Avoid starting redundant Studio servers.

### Proposed CLI contract

These are proposed Flame commands to implement. Existing third-party tools do not provide them. Preserve equivalent verbs if an existing CLI already works. Provide `--help`, human-readable diagnostics and stable `--json` responses. A command listed only on the roadmap should be labeled planned. Never return a successful empty result for it.

```text
flame doctor --json
flame init --project ./demo
cd ./demo
flame new impact-spray --template impact --seed 742
flame validate impact-spray --target roblox
flame plan impact-spray --quality low --json
flame bake impact-spray --changed
flame build impact-spray --quality all
flame preview impact-spray --offline --times 0,0.08,0.25,0.6,1.2
flame export impact-spray --target rojo --out ./dist/impact-spray
flame preview impact-spray --studio --mode gameplay
flame capture impact-spray --markers --view player
flame review impact-spray --mode standard
flame diff impact-spray --from r001 --to r002
flame restore impact-spray --revision r001 --dry-run
flame install impact-spray --dry-run
flame update impact-spray --dry-run
flame remove impact-spray --dry-run
flame assets upload impact-spray --dry-run
flame audit impact-spray --report
```

After initialization, change to the created project directory before running the remaining commands. Support explicit project paths from other directories. Expand the proposed interface as needed for the later milestones, document any change and keep examples executable against the actual CLI. A phrase such as “make the second revolution faster” is interpreted by the coding agent, which changes validated creative data. A custom natural-language parser is unnecessary.

For automated use, return schema version, action, effect ID, revision, backend, target, quality, status, diagnostics with field paths, output paths, dependencies, elapsed times, warnings and a next action on failure. Separate machine output from progress logs. A worker may return `needs_studio`, `needs_approval`, `unsupported` or `failed`. None is a successful Studio test. Distinguish configured, detected and actually exercised backends. Make long bakes interruptible and resumable.

## 6. The project contract and first runnable test

Store a compact editable project. The original description, reference files or links, art direction, timeline, binding definitions, seed and asset recipes are authored inputs. Derived images, meshes and compiled schedules are separate. Studio-specific asset IDs live in a per-owner mapping outside the art source. A creator change must never silently reuse another owner's restricted asset.

### Minimum runnable fixture

Use this as the first input or migrate it explicitly to a better schema. It represents a small collision flash for my game Crash Cars for Cash. It is a cheap test of the same machinery needed for a cinematic ultimate. Make the two recipes meaningful built-ins. Each should generate original artwork on the CPU, even in a clean headless environment.

```json
{
  "schemaVersion": 1,
  "id": "impact-spray",
  "seed": 742,
  "durationSeconds": 1.2,
  "bindings": [
    {"id": "contact", "kind": "transform", "required": true}
  ],
  "assets": [
    {"id": "streak", "recipe": "tapered-streak", "resolution": 128},
    {"id": "puff", "recipe": "soft-dust", "resolution": 128}
  ],
  "markers": [
    {"id": "hit", "time": 0.0},
    {"id": "clear", "time": 1.2}
  ],
  "layers": [
    {
      "id": "sparks",
      "kind": "burst",
      "binding": "contact",
      "space": "world",
      "asset": "streak",
      "startMarker": "hit",
      "offsetSeconds": 0.0,
      "lifetimeSeconds": 0.45,
      "count": 48,
      "color": "#FFB453"
    },
    {
      "id": "dust",
      "kind": "burst",
      "binding": "contact",
      "space": "world",
      "asset": "puff",
      "startMarker": "hit",
      "offsetSeconds": 0.08,
      "lifetimeSeconds": 0.9,
      "count": 12,
      "color": "#938A80"
    }
  ],
  "quality": {
    "low": {"sparks": {"count": 14}, "dust": {"count": 4}},
    "medium": {"sparks": {"count": 28}},
    "high": {}
  }
}
```

With base defaults merged independently into each tier, high emits 60 particles, medium 40 and low 18. Sparks start at zero. Dust begins at 0.08 s. Nominal endings are 0.45 s and 0.98 s. At 1.2 s a completed cast owns no transient scene objects. The fixture must exercise a zero-time event, a delayed event and a quiet tail. Make those test assertions. Define velocities, directional spread, drag, acceleration, size and opacity curves explicitly in an editable preset. Orient the spark fan to the supplied contact normal, and keep the world-space dust behind when the vehicle leaves.

Generate preview frames and a contact sheet with consistent framing, a readable time label outside the artwork and contrasting backgrounds. Use a simple CPU compositor for the two-dimensional fixture or an existing renderer. Never build an entire 3D renderer just for this. Include an unlabelled export of each transparent source asset. If Studio cannot be reached, produce the actual compiled Luau data, a test runner, a mapping report and exact verification steps. Mark local images awaiting import. Supply a clearly separate asset-free native fallback so I can validate timing and cleanup before any upload.

### Data that must survive authoring and compilation

- Give every effect, layer, marker, asset, emitter, rig, clip, attachment and dependency a stable ID. Names are editable labels. Never use an array index as the only identity. Define migrations and refuse unknown future schema versions with a clear explanation.
- Specify units. Use seconds, studs, documented source angle units, explicit color space, alpha convention, handedness, axis conversion, scale and pivot policy. Define local forward, up and surface-normal orientation. Test an asymmetric object with distinct axes, offset pivot and named tip to catch mirrored transforms and double scale conversion.
- Support world, local, character, tool, socket, target, camera and surface-relative bindings. Select follow continuously, sample once, detach with inherited velocity, fade, freeze at last good pose or cancel on missing target. Define a separate policy for required and optional references.
- Preserve reference intent. Save the original request, constraints to keep, style notes, current editable settings and art provenance. Capture palette, visual hierarchy, silhouette, depth cues, material character, motion language, camera rules, duration, intended hardware and existing assets to reuse. A reference image guides decisions without becoming a shipped texture by accident.
- Define validation for unique IDs, cross references, finite values, duration, ordered curves, marker cycles, texture dimensions, nonzero scales, color formats, unsupported fields, dependencies and valid output locations. Reject unsafe file references, remote code, executable expressions inside project data and unreasonable allocation requests before running tools. Include the failing field, cause and likely fix.
- Treat authoring files as data. Generate Luau tables using a correct serializer. No eval of free-form input, dynamic downloaded scripts, arbitrary shell concatenation or hidden runtime HTTP dependency. Keep wrapped external tools cancellable and confined to their working directories. Record versions and exit status, redact secrets, enforce time and memory limits where possible.

### Incremental builds and revisions

Build a dependency graph with a cache key per asset or operation. Include relevant input bytes, effective parameters, seed, generator and tool versions, export settings and target-specific settings. Ignore unrelated fields such as a display name or review note. Track defaults after resolution, including changes to a preset. Keep separate simulation, frame render, atlas packing, mesh export and Luau compilation stages.

A color parameter applied in Luau should change compiled data without rebaking a smoke volume. Moving the camera should invalidate affected captures and any truly camera-dependent artwork. Changing one blade bevel should rebuild only the affected mesh, dependent maps and captures. A baked lighting change invalidates the rendered frames while preserving the fluid motion cache. Explain any extra invalidation.

Use deterministic per-layer random streams derived from a stable seed and stable identity. Changing the order of unrelated layers must leave other generated designs intact. Do not assume Python and Luau RNGs agree. Either bake the sampled values, implement one explicitly tested cross-language generator or specify which choices are engine-controlled. Roblox particle emission may vary. Prove schedule and parameter parity across platforms, use numerical tolerances or visual comparisons for variable outputs, and avoid promises of identical pixels across GPUs.

Keep revisions immutable. Store a parent ID, editable inputs, dependency manifest, build outputs or recoverable references, visual evidence, test results, my notes, locked parameters and reason for selection. Stage outputs, validate and commit atomically. Leave the last good build usable after crashes, cancelled jobs or disk exhaustion. Preserve user pins. Offer a storage report and a safe dry run for cache cleanup. Never erase authored files as part of clearing a cache.

## 7. The timeline shared by Flame VFX and Flame Motion

Every important creative decision should be addressable by name or time. A scene has a duration, targets, camera policy, start and end conditions, phases, named markers, layers, curves and cleanup rules. Build time controls before collecting dozens of effects. I need to change the third revolution, pause at the exact frame before release, or move a flash with an impact marker.

```mermaid
flowchart TD
    A["Scene time and markers"] --> B["Flame VFX"]
    A --> C["Flame Motion"]
    B --> D["Particles and surfaces"]
    B --> E["Atmosphere and destruction"]
    C --> F["Rigs and objects"]
    C --> G["Camera tracks"]
    D --> H["Synchronized playback"]
    E --> H
    F --> H
    G --> H
    H --> I["Review and cleanup"]
```

### Scene planning before art

For each new effect, write a short scene sheet the agent can reread cheaply. Answer the following.

1. What is the first recognizable shape, how big is it compared with the character, and where does the viewer look?
2. What creates anticipation? At roughly two seconds, what is visibly different? What communicates direction, weight and increasing energy?
3. Which marker is the main impact? What is deliberately quieter immediately before it? Which action or pose motivates it?
4. What changes after impact? What remains briefly on the ground or in the air? When does the last persistent state disappear?
5. Who can see it, whose camera may move and what must remain readable during normal gameplay?
6. Which assets must be custom, which can be reused, which are expensive and what will a low-cost version retain?

If a short prompt leaves harmless gaps, state reasonable, editable assumptions and proceed. Ask about a missing target, rig, ownership decision or a major creative conflict only if needed. If I supply a reference, identify three to five actionable traits, such as a sweep rising from the lower left, strong cool rim, dark center and thin warm accents. Preserve my feedback as named constraints.

### Timing semantics

- Evaluate from one authoritative scene clock. Use an injectable clock for tests, monotonic elapsed time for local play and a server-aligned start time for synchronized visuals. Author in seconds. Store any animation frame rate explicitly. A rendered frame index is never the canonical timeline.
- Support absolute times, offsets from named markers, short sequences, overlap, phase groups, loop boundaries, delays, sustained effects and finite tails. Define local track time, rate changes, pause and scrub behavior. Reject ambiguous cyclic dependencies. Make a marker shift propagate without manually adjusting each dependent layer.
- Continuous curves give a value at time t. Discrete events fire once when an interval crosses their marker. Define a separate initial dispatch for t = 0, then process (previousTime, currentTime] in a stable order. A dropped frame that spans three markers should process the valid events once. Explicitly handle late joins, holds and loop wraparound. Skip expired transients instead of playing an entire backlog on one frame.
- Give simultaneous events a deterministic order using dependencies, priority and stable ID. Decide when a sample reads the pose, when it places attachments and when it emits. Fire the visual impact once even if an animation event and a time fallback both arrive. Key deduplication by cast, marker and loop number.
- Support scalar, vector, orientation, transform, color, opacity and size tracks. Supply constant, linear, smooth ease-in/out, cubic and editable tangent options where meaningful. Use robust rotational interpolation and explicit unwrapped angles for multi-turn spins. Avoid treating 720° as equivalent to no rotation.
- Support acceleration by authoring angular position over time or integrating a speed curve predictably. A two-turn test should still complete two rotations on a slow frame rate. Use frame-rate-independent smoothing and spring behavior. Limit overshoot on opacity, size and near-zero scales.
- For a preview seek, recreate reproducible owned state and warm up only necessary history. Native particle and physics state may require reset and replay from a checkpoint. Label approximate scrubs. A scrubbing editor must never invoke game damage, network actions or rewards.
- Record cue tracks for camera, character, props, energy, light, atmospheric details, debris, surface position, flow and cleanup. Support optional references to existing game-owned cues, without requiring an audio tool or generating a soundtrack.
- Make interruption a first-class path. Support cancellation, target destruction, death, respawn, unequip, distance culling, level changes and replacement by another cinematic. Every track declares how it ends and how original state is restored.

## 8. Geometry, Blender, Sculta and supplied assets

Procedural geometry means directing existing modeling tools with data or scripts. Use it when it improves editability or variation. I do not want to pay token and maintenance costs to reinvent a full 3D engine. A sword I already own should be usable immediately. Support three paths through one asset interface.

| Path | Situation | Result |
|---|---|---|
| Import and preserve | I supply a finished blade, rig, car or creature | Keep the original untouched and bind the effect to named sockets or a small mapping |
| Generate | I need controlled variations of an energy ring, crystal, segmented shield or blade | Save the recipe, source, seed, editable parameters, validation and export |
| Combine | A detailed existing sword needs a moving lightning sheath | Keep the blade, generate its surrounding art and animate both through shared bindings |

### Blender worker

Use background Blender for characterful weapons, sculpted or organic forms, creatures, vehicles, complicated profiles, skinning, UVs, shader baking, camera rendering, fracture preparation and fluid work. Use its Python interface, curves, modifiers and Geometry Nodes where useful. A live Blender MCP connection may help manual art direction later. The headless build should use a reproducible file-based job.

- Detect the executable, installed version, bundled Python, available render engines, device support and installed extensions. A target version may be selected by the repository. Validate it with a tiny render and export before attempting expensive jobs. Keep the orchestration Python and Blender's Python environments separate.
- An example invocation pattern to verify against the installed version is `blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python trusted_worker.py -- job.json`. Use an argument array and absolute resolved paths. Only run worker scripts from reviewed code. Disable untrusted automatic execution. Open supplied files carefully and write derivatives to staging. Verify both exit status and output manifest.
- Each job describes its input assets, task, unit scale, quality profile, seed, settings, time and storage budgets, expected outputs and version. Capture progress, actionable errors, frame numbers and cancellation. Avoid making one Blender process per vertex, frame or minor edit. Batch related tasks where that reduces startup time.
- Export editable sources where practical plus transport assets and preview renders. Pick GLB, glTF, FBX or OBJ according to the tested target and features. Record loss of hierarchy, armature, materials or animation. A Blender shader graph, arbitrary modifier stack or simulation cache does not automatically become Roblox behavior.
- Use object-scale checks, pivot conventions, normals, hard edges, UV continuity, mirroring, separate material slots and triangle counts suitable for the target. Bake or simplify unsupported features. Keep rig and texture names stable. Inspect the imported result in Studio before treating a successful file write as interoperability.

### Sculta worker, previously Forma

Look for the independent `wrong-nebula/sculta` project and verify its current name, version and documented CLI. It is a Rust modeling tool aimed at agent-driven geometry. Prefer the direct CLI for repeatable build jobs. Use its MCP or skill only if the installed version and workflow benefit.

- Evaluate it on rigid components such as geometric swords, guards, repeating fins, seals, extruded symbols, rings, crystals, mechanical housings and debris. Prefer Blender for sophisticated UV work, rigging, complex organic detail, animated deformations and fluid renders.
- Start with a tiny strict build, inspect the output, render more than one view and round-trip it through the destination. Where supported, check `sculta eval --strict --out piece.glb piece.sculta` and `sculta render --view quad --out piece.png piece.sculta` against local help. Keep the input script. Respect intentional thin sheets that are open by design by routing them to an appropriate backend. Never silently disable geometry safeguards to force a solid through.
- Test orientation, uniforms, unit scale, multi-part preservation, topology, material translation, pivot and UV behavior. Reject unintended open solids, disconnected parts, reversed faces, needle triangles, NaNs or missing cut faces. Offer a supported repair or switch backend with a clear reason.
- Benchmark a geometric guard, a curved ring with repeating details and a faceted shard set in both tools. Compare cold start, warm batch, source length, failed attempts, authoring time, peak memory, resulting triangles, actual edit effort, import fidelity and appearance from the same views. Use host token reports only when available. Script length is a proxy. The project's reported 3.49-fold difference in completion tokens on its modeling tasks is no promise about our VFX workload.
- Treat companion projects such as Hullyeah for mesh preparation and BoneDry for rigging as research candidates only. One demonstrated gap is enough reason to investigate a helper. Adding a whole toolchain before measuring that gap is wasteful.
- If Sculta is absent, keep imports and Blender usable. If both are absent, the core can still use approved sample input, procedural 2D art and native Roblox primitives. An asset that requires a missing backend should retain its unresolved recipe.

### Sword acceptance test

Create an original stylized sword or bind an existing one. For the generated option, design a readable silhouette from the camera distance first. Use a tapered diamond or flattened hexagonal blade profile, a deliberate spine and tip, meaningful bevels, a fuller where justified, a guard that connects to the blade, a usable grip and balanced pommel. Use existing loft, sweep, curve or extrusion tools. Expose length, profile, thickness, curvature, guard shape and accent material. Add surface detail after the silhouette works. Avoid spending geometry on invisible ornament.

Define root, grip, guard, blade base, edge and tip bindings. Inspect side, front, three-quarter and gameplay views. Check for a floating guard, mirrored tip, broken normals, unusable grip, excessive thickness or a blade that disappears edge-on. Swap the generated model for a supplied one using a socket map. The same timed energy effect must still fit both assets. No destructive edits to the original model.

## 9. Texture design, shader baking and reusable artwork

Choose the method from the visual job. Procedural art and painted art should coexist. A magic insignia may need a sharp authored design while its surrounding turbulence is generated mathematically. A specific dragon eye might come from approved artwork. A time-varying current around it might use a noise field. Favor the best silhouette and movement at Roblox viewing distance.

1. **Procedural images.** Implement small composable operations through mature image or array libraries. Useful controls include radial and angular gradients, signed distance shapes, smooth masks, threshold and falloff, seeded value or gradient noise, fractal sums, ridged patterns, domain warping, curl-like flow, streaks, tapered strokes, forks, cracks, sparks, rings, spirals and ramps. Add an operation only when an example uses it. Keep node graphs or recipes data-driven and bounded.
2. **Shader art.** Use Blender material nodes or a verified offline shader backend to paint energy, plasma, fire edges, nebulae, erosion, interference bands, animated runes, surface detail and emissive masks. Bake the intended outputs into images. A UV bake on a prop and a transparent camera render of a volume are distinct operations. Do not attempt to run desktop GLSL inside an ordinary Roblox experience.
3. **Supplied or specially made artwork.** Accept original painted, illustrated, externally generated or artist-edited assets I have the right to use. Store origin and permissions. Preserve the source and make derivative textures at target sizes. No dependency on a paid image model. Prefer an existing high-quality asset when generation would lower quality.
4. **Library reuse.** Build a local searchable index of effects, layers, sockets, recipes, meshes, atlases, previews, palettes, licenses, tags, ownership and performance reports. A reusable texture may appear in multiple projects. Keep published mappings scoped to the correct Roblox creator and experience permissions. Shared templates are versioned so changing one does not silently alter older games.

### Quality checks for texture outputs

- State which channels represent color, emission-like intensity, opacity, roughness, normal data or a mask. Do lighting math and compositing with a declared linear/display conversion. Treat data maps as data. Document straight versus premultiplied alpha and convert deliberately at export. Test mid-gray and saturated edges under transparent pixels.
- Use a transparent RGBA PNG where appropriate. Preview over black, white, middle gray and a representative scene. Look for black rectangles, pale outlines, stair steps, crushed shadows, banding, color shifts, incorrect gamma, unwanted borders and seams when tiled. Include a checkerboard proof and an unmodified production image.
- Render extra resolution where it improves a fine line, then downsample correctly. Keep enough padding inside atlas cells, extend edge colors under transparent borders when needed, and check neighboring frame bleed at distance. Preserve a common pivot and bounds across animation frames. Avoid per-frame trimming that makes the image wobble.
- Generate grayscale or neutral masks when runtime tinting can provide useful variants. Keep baked color when the design depends on multi-color structure. A palette swap should not erase subtle internal contrast. Include an option to lock highlight values separately.
- Validate tileable textures at both boundaries and looping motion at the first/last transition. Use periodic sampling over a complete cycle without duplicating its first frame. For irregular smoke, use a tested loop construction or a one-shot. Avoid ping-ponging an irreversible explosion.
- Record width, height, source hash, color convention, kind, generator version, variant, estimated decoded footprint and target use. A compressed PNG's disk size is a poor measure of runtime memory. Verify the image at its actual in-game size, with intended transparency and lighting.
- Treat bloom as an accent. Protect the effect's silhouette and the player's pose even at low graphics settings or when bloom is unavailable. Prefer a few purpose-made layers with a clear role over a dozen unrelated glows.

## 10. Blender fluids into Roblox flipbooks

This is a priority feature. Be precise about what is happening. A Blender fluid cache stores simulated motion for authoring. A camera can render that motion to transparent frames. Roblox can play those frames as an animated particle texture. The particle itself can move through a three-dimensional scene, while its image shows the baked viewpoint. There is no live Blender pressure, velocity or density field in that image. A player walking through it will not cause the original fluid to separate around them.

Choose the illusion according to the shot.

| Desired result | Technique |
|---|---|
| Brief smoke plume, exhaust puff, fire burst, ink swirl, dust impact | One or a few animated sprites with custom alpha, position, scale and timing |
| A large vortex seen from several angles | A true ring or bent surface for silhouette and depth, plus smaller animated wisps and debris at different radii |
| Water breaking around a moving creature | Animated wave geometry, timed splash cards, foam ribbons and contact-triggered droplets |
| Apparent reaction to a nearby moving character | Drive emission location, direction, layers and flow parameters from the contact or velocity. State that the response is approximated. |
| A hero effect the camera orbits | Compare front, side, rear and overhead views. Use mesh or rig motion for bulk, layered cards for fine detail and view-dependent variants only where justified. |
| Actual arbitrary fluid interaction | Document the required behavior and test a bounded native approximation separately. Do not call a prerecorded flipbook a real-time fluid simulation. |

```mermaid
flowchart TD
    A["Fluid brief"] --> B["Blender domain and source"]
    B --> C["Cached simulation"]
    C --> D["Transparent frame sequence"]
    D --> E["Atlas and playback data"]
    E --> F["Studio flipbook"]
    E --> G["Reduced or static fallback"]
    F --> H["Motion and memory checks"]
    G --> H
    H --> I{"What needs revision?"}
    I -->|Timing| E
    I -->|Appearance| D
    I -->|Flow| B
    I -->|Pass| J["Reusable effect asset"]
```

### The actual pipeline

1. Specify the event, duration, physical scale, intended framing, whether it loops, direction, source shape, required perspective, color and acceptable cost. Select gas, fire, liquid or a deliberately stylized two-dimensional approximation.
2. In a separate Blender job, build a small domain, emitter and optional obstacles. Expose resolution, frame range, initial velocity, density, fuel or heat as appropriate, gravity or buoyancy, turbulence, vorticity, dissipation, time scaling, substeps and available noise/detail controls. Map them to real, version-supported properties. Save effective settings and any unsupported controls. Keep flow objects inside the domain. Ensure domain bounds accommodate the intended motion.
3. Run a short, low-resolution draft before a final bake. Detect unsupported headless operators and extension requirements. Save the scene and provide a clear local execution path if the background worker cannot perform that operation. Write cache data outside the source asset, cap storage and worker count, and provide cancel/resume behavior supported by that bake mode. Avoid assuming the GPU accelerates the simulation solver because it accelerates a render.
4. Choose camera projection based on the intended sprite. Render with a locked camera, transparent film and consistent bounds that contain the full motion. Keep a fixed origin across all frames. Inspect the alpha, particularly luminous fire, thin wisps and glass-like liquid. Produce a transparent image sequence and a small numbered overview. Keep scene lighting and view-transform details with the job.
5. Sample motion at explicit times. Skip empty lead-in or tail only when the timeline accounts for the change. A one-shot holds distinct frames across the lifetime. A loop samples a periodic interval and excludes a duplicate terminal sample. Detect missing frames, empty alpha, frozen or duplicated output, accidental clipping, large jumps in coverage and inconsistent dimensions.
6. Pack row-major with verified orientation into a supported grid. Include inner padding inside every cell. Test with a calibration sheet containing easily distinguished numbers, arrows and colors before trusting the artistic atlas. Export a production atlas without calibration artwork, a representative single-frame fallback PNG, optional smaller sheets and a playback manifest.
7. Record source frame times, atlas width/height, rows, columns, cell resolution, padding, useful content rectangle, orientation, normalized pivot, lifetime, intended mode, intended rate where applicable, start-frame policy, scale, opacity curve, color and fallback. Verify that the uploaded image and returned image ID point to the correct resource.
8. In Roblox, configure a native ParticleEmitter with the correct texture, FlipbookLayout, FlipbookMode, FlipbookStartRandom, lifetime, size and transparency. For a synchronized impact, use a deterministic start and a controlled emit count. Set acceleration, orientation, lock-to-parent and motion intentionally. Avoid overlapping several identical billboards in the same plane.
9. Verify first frame, progression, end time, seamless loops where applicable, distance, edge bleed, clipping, empty cells, lighting and the fallback. Capture at least one motion sample when playback timing is in doubt. Check the actual upstream docs for the target version and run a Studio test.

### Worked fixture with known numbers

Make `smoke-pulse` the first real simulated example when Blender is available. The initial target is a compact burst that curls upward, rolls at the top, thins and disappears. It should feel dense at the base with sparse edges. Save its simulation source. Start with this deliberately modest test, then change sizes when measurements justify it.

| Setting | First test |
|---|---|
| Duration | 0.8 seconds |
| Source | 16 distinct transparent samples |
| Atlas | 1024 × 1024 px, 4 × 4 cells |
| Cell | 256 × 256 px including padding |
| Initial inset | 8 px on every edge, 240 × 240 px usable area |
| Native layout | Enum.ParticleFlipbookLayout.Grid4x4 |
| Native playback | Enum.ParticleFlipbookMode.OneShot |
| Lifetime | Fixed 0.8 seconds |
| Start random | False |
| Effective cadence | 16 frames / 0.8 seconds = 20 frames per second |
| Smaller variant | 512 × 512 px atlas, 4 × 4 cells, adjusted inset |
| Static fallback | Separately exported puff, animated in size and opacity |

In OneShot mode Roblox spreads the frames across the particle lifetime. Do not depend on FlipbookFramerate to control this case. For a looping animation, set a supported FlipbookFramerate and test the loop period. Current Creator Hub guidance lists standard grids 2 × 2, 4 × 4 and 8 × 8 plus custom layouts, and lists 30 fps as the maximum FlipbookFramerate. Check the live API and actual client before relying on a custom grid or optional blend setting. At fixed atlas resolution, an 8 × 8 sheet yields 64 samples but only 128 × 128 pixels per cell at 1024 square. More frames can make a worse hero image.

Estimate raw RGBA8 base-level memory as width × height × 4 bytes. This example is 4 MiB uncompressed for the large sheet and 1 MiB for the smaller one. These are planning estimates for individual sheets. Actual client representation, mip levels, compression, duplicate residency and other assets change measured cost. Roblox may disable flipbooks under memory pressure. Give low quality an explicit static or reduced choice and keep a readable secondary shape even if animation stops. Do not assume the runtime exposes a reliable notification for every automatic downgrade.

On machines without Blender, test the identical packer and playback math with an original synthetic calibration sequence. Label that test `synthetic`. Only a verified solver cache and rendered motion qualify for the simulated version. Keep an example of vehicle exhaust, a magical ink cloud and a splash as later reuse cases.

## 11. Dynamic surfaces • the signature VFX feature

I want an effect that feels like a moving painting suspended in space. A broad strip of violet silk should curl away from the player, overlap itself, catch a thin gold rim, carry moving strands through its folds, then separate into smaller ribbons that retain the same artwork. It should still have volume when seen from an angle. Preserve this as a first-class feature.

Treat three things independently.

- **Shape** controls the actual path and cross-section in 3D space.
- **Artwork** controls where the painted detail lies and how it flows relative to that shape.
- **Separation** controls when and where pieces detach and how the pattern continues.

### Build in ascending order of cost

| Path | Use | Honest limitation |
|---|---|---|
| Beams and trails | Cheap flowing ribbons, weapon streaks, arcs and wisps | Good directional movement, limited control of a broad sheet and its folds |
| Animated or skinned strip | Smooth wide cloth, fins, wave crests, curved energy | Bones bend the surface. They do not automatically scroll an arbitrary painted pattern. |
| Multiple rigged strips with baked overlays | Stable silhouette plus flowing accents and prepared tears | Art direction can hide a seam. Check it from the side. |
| EditableMesh where available | Changing vertex positions, UVs and fine controlled deformations | Permissions, ownership, allocation budgets, CPU cost and engine capabilities must be tested |
| Preauthored fragments or smaller ribbons | Reliable separation into a known arrangement | The split follows prepared paths. Label it as a prepared tear. |

### Implementation details

- Define a rest surface indexed by length u and width v, a centerline, an orientation frame and a width profile. Sample by arc length for even detail. Sweep a cross-section along the path. Use a stable transported orientation frame with a fallback for near-parallel tangents to avoid sudden flips. Author roll and twist explicitly.
- Start with a small, bounded mesh or bone chain. Separate big motion from wrinkles. A traveling low-frequency bend, delayed motion down the length, changing width, mild lateral sway and sparse edge ripples usually read better than identical sine waves on every vertex. Preserve attachment anchors and taper the tip. Keep velocity continuous unless a deliberate snap is requested.
- Express a testable surface as P(u,v,t) = center(u,t) + side(u,t) × width(u,t) × (v − 0.5) + normal(u,t) × ripple(u,v,t). Use an orthonormal frame and measured local units. Customize with enveloped waves and controlled noise. This small effect-specific calculation is worthwhile. A general finite element cloth solver can wait.
- Paint UVs in rest space. Store the original UVs and separate phase, flow speed, direction, scale and distortion. For supported paths, sample a periodic pattern as U = Urest × tileCount + flow(t) and V = Vrest + boundedWarp(u,v,t). Handle wrapping and seams explicitly. A repeating Beam with TextureSpeed can suggest moving lines over a lower-cost ribbon. Use animated UVs only on a surface that actually supports them.
- Let me freeze the shape while the painting flows, freeze the painting while the shape bends, then enable both. One texture should move faster than the underlying fold while another stays pinned. This is a core acceptance test.
- Build a prepared tear first. Store the parent fractions, rest coordinates, world transforms, local velocity and texture phase at the break marker. Adjacent child pieces must share consistent boundary samples at the split. Keep the original global UV range instead of stretching a complete copy of the image over each fragment. Match the visible pose on the first detached frame, then introduce separation, curl, drag, edge glow, flutter and fade.
- For truly dynamic topology, make a separate experimental implementation with a small bounded test, capability probes and correct topology allocation. Use stable vertex and UV IDs returned by Roblox. They can be noncontiguous. Prefer fixed topology for ordinary bending. Precompute static data, avoid allocating new geometry every frame and avoid rebuilding collision for cosmetic deformation. Update only visible surfaces within a measured time budget.
- Check the current Mesh / Image APIs setting, asset permissions, API calls, error cases and device memory. Never silently change settings. Catch allocation failure including a nil result. Fall back automatically to a prepared rigged strip or beams. Simulate that failure in tests.
- Consider two-sided visibility, normals, lighting, UV stretch, self-intersection, transparency ordering and culling bounds. Test a camera that moves around the surface, changing backgrounds and fast actor turns. Remove tears that produce duplicate faces or bright overlapping rectangles.

### Acceptance scene • painted energy ribbon

> Use Flame to create a wide midnight-blue sheet of energy above my right hand. Let thin gold lines flow upstream while the sheet bends downstream. It rolls over itself, splits along the middle and escapes as two twisting tails. Keep the camera free.

Supply a player view, side view and slow close-up of the separation. Check painting continuity just before and after the split, stable anchoring to a moving hand and a clean interruption during the tear. Compare high and low paths. Preserve the opposing flow directions at every tier, even when the small wrinkles are reduced.

## 12. Destruction, electricity, attachments and atmosphere

### Prepared destruction first

Create a development-time fracture job using existing geometry operations. Support a clean plane cut as the first case and seeded cell-based fracture next. Add radial breaks, directional impacts, glass cracks, asymmetric crystal shards, rocky chunks, progressive breaking, glowing seams and dissolves as art-directed variations. Check whether an optional Blender extension such as Cell Fracture is actually installed and scriptable for the chosen version. Do not build a general mesh kernel to compensate for a missing add-on.

1. Validate the input. Classify closed solids and intentional sheets separately. Record orientation, symmetry plane, parent pivot, scale, materials and outer UVs. Warn when a non-manifold input cannot produce a clean sealed interior.
2. Define impact point, local cut plane or seed distribution, fragment size range, desired number of readable pieces and budget. Reuse tested bisect, boolean or cell operations. Generate the missing interior faces. Use distinct interior UVs and a material for heat, exposed crystal, rock or metal.
3. Preserve outer artwork. Remove slivers or combine tiny fragments where safe, repair normals and eliminate overlap or missing caps. Check finite geometry, reasonable bounds and, for closed solids, reconstructed volume within a documented tolerance. Render the reassembled model beside the original.
4. Export the intact asset and all prepared pieces with stable IDs, original local transforms, pivot, center, approximate mass or area, cut normal, outward bias, start delay, spin, drag, travel and lifetime. Order by visual importance so low quality can keep the most readable pieces.
5. Trigger the swap on a shared marker. Match the old world pose and inherited movement. Handle removal of the intact appearance carefully. The normal visual implementation uses an owned clone. Avoid deleting or silently replacing map geometry. Animate a few large chunks along coherent trajectories, then use particles, dust, splinters and a short glow along the cut to sell the scale.
6. Provide a capped cosmetic trajectory model with gravity and optional cheap ground response. Keep decorative fragments noncolliding, nonquerying and non-damaging. Clean up reliably. Real physical changes to a vehicle or environment remain part of the host game's authoritative mechanics.

Validate with a dark mineral suspended above a shallow pool. Draw one diagonal heated line, hold a readable gap, reveal two distinct interior planes and release secondary fragments after the main halves diverge. Test a second version in which the two halves stay intact. A prepared cut cannot be advertised as a player choosing any arbitrary plane in real time. Consider arbitrary runtime cuts only after a separate performance and permission study.

### Branching lightning

Create a controllable three-dimensional path from source to destination. Use recursive displacement or a sampled curve with competing lateral scales. Keep endpoints exact, use a stable seed, taper width and brightness along smaller branches and thin the forks toward the ends. Expose length, roughness, branching chance, depth, angular spread, noise scale, attraction toward target, flicker rate, lifespan, color and travel direction. Cap the number of branches and segments before allocation.

Support a bright narrow core, wider colored halo and occasional fork highlights. Animate propagation, a short hold, restrained restrikes and fading afterimage. Use coherent movement across samples rather than rebuilding unrelated random bolts every frame. Let arcs connect two moving attachments or crawl around a blade. Use generated mesh sweeps for hero geometry when the viewing angle requires it, native beams for interactive movement and a baked accent for small secondary details. Test coincident endpoints, vertical paths, moving targets, long range and a missing destination.

### Persistent attachments

Support weapon auras, burning props, hand charges, moving trails, decorative orbiting shards and vehicle exhaust. Bind to a named Attachment, Bone, part, model pivot or explicit CFrame through a documented resolver. Inspect the rig before assuming names. Support local offsets, arc length, trail evolution, detach behavior and world-space lingering particles. Distinguish a persistent idle loop, a release burst and the remaining tail. Ensure two identical swords can carry different independent effects. Unequip, re-equip, replace the model, destroy it mid-cast and respawn without orphaned resources.

### Atmosphere and camera accents

Include ground rings, energy slashes, moving decals where appropriate, shock fronts, fog banks, dust, embers, stars, smoke, weather accents, darkening, brief color shifts, depth cues, restrained bloom and local lights. Align ground effects with actual surface normals and use small offsets to prevent z-fighting. Handle walls, slopes, gaps and targets in midair. Avoid applying global changes when local geometry will do. Keep a single owner for temporary client lighting and camera modifications. Track preexisting effects, resolve overlaps and release only Flame's contribution. Provide reduced flash, reduced shake and a free-camera option.

## 13. Roblox compiler, runtime and public API

Compile the source into a versioned, inspectable package with a Luau schedule, binding map, asset dependencies, native instance templates or constructors, per-tier settings, fallback policy, runtime version requirement and a usage example. Keep authoring metadata, worker code, private images, tokens, caches and review files out of the shipped package. Optimize for the common case of a game shipping multiple effects against one compatible runtime.

Use the fewest native mechanisms that preserve the art. Candidate primitives include Attachments, ParticleEmitters, Beams, Trails, bones, MeshParts, controlled lights, highlights, decals, native animation tracks and camera-local post effects. Use numerical transforms for deterministic hero motion. Generic tweens are fine for simple independent changes. Avoid an uncontrolled collection of delayed tasks and competing tweens as the main timeline.

### Desired public interface

The following is a design target for our own API. Implement the real version, document all differences and provide tested examples. The client calls a trusted, locally installed package. The API has no implied damage or combat authority.

```luau
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Flame = require(ReplicatedStorage:WaitForChild("Flame"))

local function playImpact(contact: CFrame, seed: number)
    return Flame.Play("impact-spray", {
        bindings = {contact = contact},
        seed = seed,
        camera = "gameplay",
        quality = "auto",
    })
end

local function equipAura(edge: Attachment, tip: Attachment)
    local aura = Flame.Attach("blade-current", {
        bindings = {edge = edge, tip = tip},
        camera = "gameplay",
    })
    return function()
        aura:Stop(0.15)
    end
end

return {playImpact = playImpact, equipAura = equipAura}
```

A playback handle needs an identity, status, completion notification, marker subscription with a disconnect path, graceful stop, immediate cancellation and idempotent cleanup. Document how initialization failure is reported and how to register listeners before time-zero events. Expose pause, seek, slow motion, single-step, loop and replay through the development harness where supported. Avoid leaking these controls into every shipped dependency.

### Lifetime and ownership

- Maintain one scheduler for active effects, with appropriately ordered character, geometry and camera updates. Use bounded work per frame and explicit ownership scopes. Avoid creating a per-particle connection. Avoid per-frame remote traffic, asset creation, table churn or scanning Workspace to find a target that is already bound.
- Prefer reuse of frequently used native templates. Preload only relevant assets and use a timeout. Display a designed fallback when a nonessential image fails. An unavailable essential asset should result in a visible diagnostic. Never stall the whole match indefinitely.
- A cast owns its cloned instances, connections, tweens, tracks, delayed events, temporary attachments, pools, camera claims, lighting overrides and subscriptions. Track resources at creation. A cancelled generation must never resume after an asynchronous load returns. Guard pooled instances against stale callbacks from prior casts.
- Graceful stop prevents further emission and allows a bounded tail. Immediate cancellation removes visible remnants, including stale particles and trails, and releases ownership. Reset reused templates including time, texture, transform, transparency, color, attachment references, emission, velocity, beam state and delayed work. Enforce a maximum pool size. Explain which inactive reusable resources intentionally remain after a cast.
- A missing character, switched camera, destroyed parent, unequipped tool, interrupted remote, respawn, cancelled playtest or overlapping cinematic must not strand the player. On completion, restore the original camera mode, subject, FOV, appropriate transform and input state only if Flame still owns the modification. Respect a replacement camera, new humanoid or later game override. Use a priority/ownership policy rather than blindly restoring an obsolete snapshot.
- Test the visual effect with no camera takeover, reduced intensity and in cinematic mode. Camera control belongs to the intended viewer alone. Bystanders see the world effect with their own controls. Provide a skip route and avoid binding a fixed key globally. F is a convenient preview binding. Connect touch, controller and keyboard through the game's existing input abstraction or a small labeled test action.
- The game may call Flame through a local script, ability controller, animation marker or server-approved event. For multiplayer keep the server responsible for action validity, participant scope, rate limits and start information. Send an allowlisted effect ID, cast ID, validated bindings or world transforms, seed, small approved overrides and time. Each viewer can select a cheaper tier. No arbitrary asset IDs, source code or unbounded counts from an untrusted client.
- Synchronize using a tested timebase such as Workspace:GetServerTimeNow() when appropriate. Handle duplicate, late, missing and cancelled events. For a late viewer, derive elapsed scene time, skip expired triggers and reconstruct only active layers. Avoid dependence on immediate streaming of a target. Use a short bounded resolution window and an authored fallback transform.

### Camera direction

For each cinematic, specify the subject, secondary subject, safe distance, screen position of the main silhouette, camera anchor, focus, motion curve, field of view and horizon behavior. Avoid clipping into geometry. Use camera collision checks where needed. Let the camera lead an approaching impact, pause for a readable pose and recover without a hard cut. Decide whether a target-relative camera inherits character roll. Never let an unintended spin turn the whole shot upside down.

Offer a gameplay policy with no imposed camera motion, a gentle optional accent and a cinematic policy with explicit control. Include reduced motion and reduced flashes. Frame for desktop, phone landscape and narrower views. Preserve the character, attack direction and aiming area. Check bright and dark environments. A brief flash can mark impact. A white screen that hides the moment of contact is an art failure.

## 14. Studio integration, delivery and removal

### Studio capability discovery

Start with the built-in Roblox Studio MCP when available. Ask the agent host which tools it exposes. Match the intended Studio instance and place, confirm edit versus play context and refuse ambiguous targeting. The active place can change mid-run. Recheck identity immediately before mutations. Never close unrelated places, publish, save over the user's place, switch a live setting or discard unsaved work as a convenience.

Current documentation describes operations such as `list_roblox_studios`, `get_studio_state`, `search_game_tree`, `inspect_instance`, `execute_luau`, `start_stop_play`, `get_console_output`, `user_keyboard_input` and `screen_capture`. Discover the real names, schemas, instance identifiers, modes and restrictions. Use the correct Edit, Client or Server context. A CLI command spelled `flame preview --studio` may return a host action bundle if it cannot itself reach Studio.

1. At first, use an isolated local test place or a narrowly scoped development harness in an explicitly selected project. Inspect existing structure and record a baseline. Include a reference-sized dummy, an elevated target, a plane, a wall, neutral scale markers and dark and daylight test environments. Keep a consistent camera for comparison.
2. Prove a no-upload round trip with a primitive or already authorized asset. Next prove a new custom texture and mesh. Verify each route independently. Check if a supported local import mode, tested Studio-only content path or an authorized asset is available. A desktop file path, a temporary reference URI and a published Roblox asset ID are different things. Never assume that an MCP image reference will display as a ParticleEmitter texture.
3. Check the Importer settings before any operation. Model upload may be enabled by default. Where a model preview without upload is supported, verify that the imported result survives the intended playtest. If it cannot, use a separate clearly labeled placeholder or native fallback. Keep the actual asset staged and report what remains unverified. Never secretly upload to make local preview appear successful.
4. Start a playtest, wait for the harness to report ready, bind the player and target, trigger a cast through F and again through a code path, gather marker events, screenshots and client/server output. Verify that cancellation and cleanup work. End only the playtest you own and remove temporary probes. Save the runtime's reported scene timestamp alongside a capture. A host call delayed by 200 ms is not evidence of a frame captured at the requested instant.
5. Use timed holds or deterministic replay for key stills. For timing, inertia, popping, flicker and camera moves, capture short clips with Studio's playtest video path when actually available. If unavailable, use a sequence of timed screenshots or an authorized OS-specific viewport capture. Respect capture permissions and privacy. State any frames you could not inspect.

### Rojo and direct Studio installations

Maintain two delivery modes that share one compiled package.

- For Rojo, generate modules in a dedicated path with a minimal project mapping fragment and a documented integration example. Inspect existing project roots, mappings and unknown-instance handling. Show a diff before changing configuration. Check with the installed Rojo build process in a test directory. Keep generated code clearly separated from handwritten game code.
- For direct Studio authoring, preflight instance collisions, installed version, runtime dependency, target place and existing references. Only create or update the instances owned by this package. Never allow a direct edit to fight an active Rojo mapping. Record the source of truth per managed path.
- Prepare an install receipt with package ID, revision, owner, resolved asset map, runtime version, affected stable instance identifiers, expected parents and fingerprints of managed content. Handle an existing unrelated folder named Flame without overwriting it. An unchanged reinstall must be a no-op. Updating one effect preserves another and preserves my patches or reports an exact conflict.
- For edit-time integrations that actually have permission to use ChangeHistoryService, wrap a complete local edit in a supported recording via TryBeginRecording and FinishRecording. Verify Undo and Redo on a disposable place. Respect plugin security and actual MCP capabilities. If group recording is unavailable, offer an explicit reversible transaction using the receipt and verified snapshots. Do not advertise one Studio undo until you have tested it. A plugin helper is optional only if it solves a proven gap.
- Stage and validate before replacing a working effect. Inject a failure halfway through installation and test rollback. Check user edits before restoring anything. If the current version differs from the receipt, show the conflict and preserve unrelated work. Removal targets only owned instances. Shared runtime removal requires no remaining dependent effects. Preserve the source project and shared external assets.
- Distinguish ending one cast, stopping all owned casts, undoing the last edit, uninstalling a package, restoring an earlier creative version and undoing a cloud action. Removing local references cannot undo an upload, a moderation decision or a live publish. Make these distinctions visible in CLI output.

### Publishing and ownership

Produce an upload plan before making any external write. Show destination creator type and ID, selected experience if relevant, all new and reused assets, format, size, any known fees, requested access, existing mappings and planned local changes. Get my scoped approval. If I requested only a preview, do not upload. An asset upload approval grants no authority to publish a place.

Current Roblox documentation describes Open Cloud via Studio MCP using `open_cloud_invoke` when the relevant scopes and upload folders are authorized. Prefer a suitable already-permitted route. The user controls these permissions. Never move files across permission boundaries to bypass restrictions. A standalone Open Cloud adapter can use a correctly scoped user-managed credential if separately configured. Keep secrets outside the project and out of logs. A local bake or preview must not demand an Open Cloud key.

- Use the live supported asset types and limits. For a texture, prefer a supported Image upload and verify the ID used by the runtime. A Decal and its underlying image may have different IDs.
- For an original FBX, glTF or GLB, evaluate the Studio Importer or the supported Model upload flow. A Model can contain several MeshParts. Resolve actual imported geometry and hierarchy. A Model ID cannot be substituted blindly for an individual mesh ID. The Open Cloud Mesh upload category has separate restrictions and is not a generic destination for a newly generated GLB.
- Check current triangle, unit, material and rig limits. glTF and FBX can produce different instance hierarchies and imported names. Use a verified template or a supported mesh creation method. Avoid assigning a read-only MeshPart.MeshId at runtime. For character animations use the supported animation authoring, import and ownership route for that asset type.
- Key deduplication by asset content, effective import settings, creator scope and destination type. Always verify actual access for the target experience. Check before retrying an ambiguous upload. Track asynchronous operation handles, poll with backoff, account for throttling and capture failures without exposing secrets.
- Record pending moderation, asset creation, permission and load validation as distinct states. A completed upload can still be unusable in the destination. A partially failed upload resumes from verified results. Retain the previous complete asset mapping until the new package is usable. Test under the intended ownership and client context.
- Generate the final package, sample invocation, release checklist, warnings, upgrade instructions and uninstall receipt. Let me decide when to modify a real game. Publishing is a separate explicit action.

## 15. Review and revision

Build three independent stages of quality control. First, technical checks that run cheaply without a model. Second, the author watches the actual result and makes focused corrections. Third, when requested or selected by the review profile, a fresh critic judges the scene from the supplied brief and captures. I have the final artistic say.

### Technical review

The procedural auditor should produce structured findings with severity, affected layer or marker, observation, expected condition, suggested repair and evidence path. Separate hard errors from artistic suggestions. Examples include nonexistent bindings, missing or inaccessible assets, failed jobs, nonfinite transforms, negative sizes, unbounded emission, missing end conditions, invalid UVs, degenerate triangles, unclosed cut geometry, blank frames, unexplained animation gaps, leaked resources, skipped markers, camera state loss and performance regressions.

Use local analysis for basic frame statistics and overlap or clipping heuristics when helpful. Compare foreground masks, coverage, motion between adjacent frames, brightness peaks and changes in sharpness at intended moments. An intentional brief black frame or flash can be acceptable if marked. Avoid assigning aesthetic quality from image brightness alone. Store thresholds and the scene's exceptions. A blank capture must never become a passing review because an automated metric returned zero errors.

### Evidence collection

Make an evidence package per revision. Include a small shot list and an index of source, artifact ID, revision, quality, camera, viewport size, requested time, actual scene time or interval, capture backend, dropped frames, active layers and run warnings. Include an ordinary gameplay view, a three-quarter view for depth, and targeted slow motion when needed. Use a clean background and then a representative game environment.

Capture anticipation, the pose immediately before impact, first contact, peak, decay and restored control. Start with compact sheets of evenly framed thumbnails. Request higher resolution for a specific area or a short clip for acceleration and continuity. If only stills exist, mark timing confidence accordingly. If the model cannot view images, retain them for me and skip visual scores. Never describe a renderer mock, authored thumbnail or contact sheet of source textures as Roblox gameplay.

### Independent critic

Use a fresh, limited-context review session when supported by the active agent and approved usage budget. It receives the artistic brief, intended hardware and camera, approved references, mandatory user constraints and neutral visual evidence. Exclude implementation, previous scores, promotional examples, change explanations, version names and biased labels such as “improved.” Remove revealing filenames and randomize A/B order when comparing. The critic can read only selected evidence and return a review. It does not edit code, publish assets or modify the game.

A blind review requires separation from the author’s context. If a fresh context or suitable isolation is unavailable, produce the evidence packet for human review, or mark the report explicitly as an author review. No extra paid API key should be necessary. The CLI can coordinate packet export and structured result import while the host agent handles the actual review.

Use this starting rubric. Keep the score subjective and attach evidence to it.

| Criterion | Points | What the reviewer should look for |
|---|---:|---|
| Fidelity to my brief and locked direction | 15 | Required actions, mood, silhouette and exclusions |
| Staging and readability | 15 | Unambiguous focal point, actor and target legible at gameplay distance |
| Timing and movement | 15 | Anticipation, acceleration, contact, follow-through and rhythm |
| Impact and aftermath | 10 | Perceptible change of state, convincing scale and satisfying decay |
| Depth and physical coherence | 10 | Correct occlusion, perspective, attachment, weight and spatial motion |
| Art and material detail | 10 | Intentional textures, edge treatment, clean seams and consistent material language |
| Palette and exposure | 10 | Controlled contrast, coherent accents, preserved shadows and highlights |
| Camera and player comfort | 5 | Framing, continuity, control recovery and restraint |
| Originality and consistency | 5 | Recognizable design choices and fit with my game |
| Lower-quality readability | 5 | Essential shape and event preserved in the cheaper variant |

If evidence is missing for a category, mark it unassessed. Report covered points and available maximum. Do not rank two totals with different evidence coverage. The output should include a verdict, confidence, category breakdown, strongest moments to preserve, up to three highest-value fixes, time and view for each problem, visible symptom, suggested artistic change and how to verify it. An example observation is “At 6.5 s in the player view, the white disk hides the character for most of the strike. Narrow the bright center and put more energy in the outward edge.” Avoid vague advice such as “make it more epic.”

### Cost controls

| Mode | Default evidence and work allowance |
|---|---|
| Off | Build, validate and gather requested output only |
| Economy | Technical checks and a small sheet of about 4–6 key frames, no automatic independent round |
| Standard | Default for ordinary effects. One author pass, about 6–10 frames, one independent review when available and one targeted revision with verification |
| High | Up to three blind review and repair rounds, including comparison against the best retained result |
| Cinematic | Multiple views, selected motion clips, coverage of crucial transitions and a stated time, capture, job and review ceiling |

Make these configurable. If the user sets three rounds, a round means one packaged evaluation plus one bounded repair if warranted. Check the repair before preferring it. Keep final comparison inside the stated budget or label the last revision unranked. Never default to 31 model calls because a reference video showed 31 checks.

Record actual usage only when the host exposes it. Otherwise show counts of files, bakes, frames, clips, tool calls and review passes as proxies. Make costs visible before expensive work. Use cheap discovery, cached previews and cropped evidence. Stop automatic revision when the budget is spent, further changes no longer improve the evidence, a mandatory creative choice needs my judgment or my goal is met. Do not chase a perfect score.

### Revision policy and rollback

```mermaid
flowchart TD
    A["Candidate build"] --> B{"Technical checks pass?"}
    B -->|No| C["Repair failing part"]
    C --> A
    B -->|Yes| D["Capture matched views"]
    D --> E["Blind review if enabled"]
    E --> F{"Better and constraints met?"}
    F -->|Yes| G["Retain candidate"]
    F -->|No| H["Keep prior best"]
    G --> I{"Useful change within budget?"}
    H --> I
    I -->|Yes| J["Edit selected layers"]
    J --> A
    I -->|No| K["Show best to me"]
```

Bound technical retries too. Repeating a failed operation without a new reason wastes time. Always retain the last technically valid version, highest comparable reviewed version and my pinned version as distinct references. Where they differ, explain why. My explicit notes outrank a reviewer preference. A failed build, permission problem or broken camera still prevents claiming readiness. Never automatically roll back my approved changes in a live project.

Each new note should produce a minimal editable patch. Show what changes, which layers remain locked, what needs rebaking and which views will prove success. Compare aligned times and equal-quality captures. Save losing revisions with a concise reason. Offer a reproducible restore that recreates the selected project in staging before replacing local generated output.

## 16. Performance is a design constraint

Plan for real mobile players. The high-end laptop is an authoring machine. It cannot stand in for a low-memory phone. Produce a low, medium and high visual plan, plus a deliberately minimal fallback for critical resource failures. Allow automatic selection with a user override. Base downgrades on measured conditions and available resources, with hysteresis and cooldowns so quality does not visibly oscillate.

| Component | High | Medium | Low or emergency |
|---|---|---|---|
| Main shape | Sculpted or deforming geometry | Simplified rig or static mesh with overlays | A clear central silhouette and a few ribbons |
| Fluid detail | Selected high-detail sheets and layers | One shared smaller sheet | A single animated puff or a separate static image with a fade |
| Surface flow | Verified mesh deformation and animated UVs | Bone strip with textured accents | Curved beams or prepared mesh motion |
| Lightning | Tapered geometry and coherent forks | Beam core and fewer branches | One directional arc or short baked accent |
| Destruction | A few hero chunks plus secondary pieces | Reduced prepared fragment set | Two main pieces and lightweight debris marks |
| Lighting | Budgeted local lights and selective post effects | Fewer lights and overlays | Painted highlights with optional effects disabled |
| Camera | Directed cinematic if selected | Equivalent framing with fewer costly layers | Preserve direction, reduce screen coverage and honor motion preferences |

Avoid arbitrary claims such as “runs at 60 FPS on every phone.” Establish an idle baseline for the same scene, then compare with the effect active. Total frame budgets of about 16.67 ms for 60 fps and 33.33 ms for 30 fps cover the entire game. Flame receives only part of that budget. Record provisional targets and revise them when real measurements exist.

Collect the following measurements when the test environment supports them.

- Cold and warm first cast, initial load stalls, frame-time median, p95 and p99, CPU script time, renderer cost, memory baseline, peak and recovery, object counts and pooled capacity. Identify measurement method and unavailable metrics.
- Total distinct textures, estimated atlas footprint, visible triangles and vertices, active particles, emission per second, burst counts, live emitters, beam segments, transparent area, dynamic lights and active deformations. Particle counts alone do not reveal the cost of multiple full-screen translucent layers.
- Cost of a single cast, three simultaneous casts, a crowd case appropriate to the target, a distant/off-screen effect, repeated cancellation and a persistent attachment. Compare empty and populated scenes. Keep trial duration, graphics setting, camera, device, resolution, sample count and warm-up consistent.
- A repeat test of 100 short casts including cancellations. Verify that active handles, outstanding tasks, event connections and orphaned transient instances return to baseline after tail expiry and pool settling. Measure memory trend over repeat batches. A bounded pool or engine cache may retain some memory. Explain what remains.
- A physical phone test before marking mobile performance verified. Studio emulation is useful for framing and input. It cannot establish the performance of a particular phone. Use Roblox profiling tools and a device run where possible.

Suppress off-screen details, scale counts by distance, bound resource pools, share texture references and update distant details less often. Keep sampling based on elapsed time. Preserve the exact moment of contact and attack direction. Cull background detail before the main silhouette. A fallback should still look designed. If current Roblox documentation lists engine caps, treat them as outer bounds. Do not use an emitter's maximum rate as a quality target or assume a continuous-rate cap also defines every burst.

## 17. Flame Motion • planned second product, shared foundation now

The first VFX implementation already needs object trajectories, attachment tracking, event synchronization and temporary camera direction. Put those in the common timeline once. After the VFX pipeline passes a real Studio test, expand Motion so it can also be useful without VFX.

### Motion features to plan and build

- Inspect a rig and map its joints, bones, root, rest pose, local axes, limits and contact sockets. Handle R6, R15 and custom rigs by explicit capability and mapping. Do not assume a humanoid name guarantees a particular joint layout.
- Create or adapt poses and clips with meaningful key poses, breakdowns, anticipation, weight transfer, overshoot, follow-through and settling. Support grounded steps and turns, hand reach, equipment handling, combat choreography, jump and land, recoveries and basic procedural locomotion.
- Use existing Blender animation/rigging tools and supported Roblox animation features. Check the exact export path for rigs and clips. Inspect the authored movement on a rig with the actual target proportions. Favor API-supported clips for repeatable actions and procedural adjustment for live targets.
- Add inverse kinematics for hands, foot placement and reaching a changing target. Define chain root, end effector, target, pole where relevant, weight, limits and blend duration. Test unreachable targets, near-singular poses, moving floors, planted contacts, pole flips and smooth transitions back to authored movement.
- Blend locomotion and upper-body actions deliberately. Respect animation priority, fades and ownership of each joint. Avoid fighting existing game animation controllers. Define how root motion appears visually and which actions require game-approved movement. Never teleport the real character to correct an artistic pose.
- Add secondary motion for capes, tails, equipment and vehicle attachments with stable damped response. Support additive recoil, camera framing, pose offsets, weapon inspection, NPC entrances, object paths, vehicle banking and cinematic turns. Keep actual game suspension and vehicle control in the host game.
- Investigate facial animation only for compatible rigs and verified workflows. Treat transferable motion, retargeting and facial support as separately tested capabilities. Save original clips and rig mappings.
- Connect Roblox animation markers through the supported event mechanism such as AnimationTrack:GetMarkerReachedSignal(). Use one source of truth per event and a tested fallback for missing markers or unavailable animations. Verify Animator ownership, replication, loading and reuse. Avoid loading a new track each frame.
- Give Motion its own visual evaluation views and rubric for unnatural poses, foot sliding, hand separation from props, body balance, weight, easing, clipping, snapping, camera movement and synchrony. Disable VFX temporarily to judge the motion, then evaluate the combined result. Add side, front and silhouette views.

### Motion acceptance tests

1. An actor draws a sword, plants a foot, performs a broad diagonal sweep and recovers. A moving blade trail starts and ends at the authored edge markers. The impact marker aligns with the decisive pose. Compare the animation alone and with VFX.
2. A hand holds a tool through a turn while the other reaches toward a moving reference. Test a target outside reach, cancellation and a swap to a different-proportioned rig.
3. A vehicle descends a slope, passes a tracking camera and triggers an existing collision event. Use the same impact-spray package from the first milestone. Show the same motion with no cinematic camera and no VFX. The car's real physics remain unchanged.
4. A short dialogue-free NPC entrance uses an existing animation and a camera move. It must remain usable without any VFX assets. Skip midway and verify control restoration.

## 18. Flagship creative acceptance scene • collapsing black hole

Use the short and detailed black-hole requests in section 1 as tests of the whole system. Make an original design. The required result is an observer understanding a force gathering matter, reaching an unstable limit and releasing it in the opposite direction. A static glowing ball with particles around it fails the brief.

### Blocking, color and composition

Place the core in front of the character at a configurable, safe distance and elevation. For the first greybox, try about 20 studs ahead, 7 studs above the ground, a core radius near 4 studs and an outer disk radius near 12 studs. Treat these values as art-direction starting points. Test a full-size character and move the subject or camera to keep the visual center clear. Put the player off the centerline enough to read their pose without obscuring the core. Include a sense of ground and horizon.

Start with deep indigo shadows, a nearly black center, thin cold rim, saturated cyan-white streams and sparse violet forks. Keep a small warm accent for contrast only if the composition benefits. Place irregular empty gaps between broad bands. Preserve the black center through the most energetic orbital phase. Split near and far disk arcs visually. The back arc should disappear behind the dark silhouette, while one near band crosses in front. Confirm the illusion survives camera movement from the side. Use true spatial arrangement before stacking bright images.

### Eight-second starting timeline

| Seconds | Visual action | Motion and camera | Evidence to inspect |
|---|---|---|---|
| 0.00–0.80 | A faint crease appears above the hand. Dust lifts before any major flare. | Hold the silhouette, then a small lean and pull-back. | Initial pose and direction read at phone size. |
| 0.80–1.50 | Thin violet fissures spread from the focal point. A narrow crescent exposes darkness. | A slow camera drift creates parallax. Small fragments tilt toward the opening. | The opening has a cause and a spatial origin. |
| 1.50–2.50 | The core opens. A tilted rim and long near-side streak sweep into place. | Player braces. Increase angular motion smoothly. | By two seconds the object reads as a black hole, with visible negative space. |
| 2.50–4.50 | Several groups of stones and dust spiral inward at different radii. The disk becomes luminous. | Follow a broad arc while keeping the dark center in frame. Delay heavy pieces relative to dust. | Background arc occlusion, depth and direction of travel are convincing. |
| 4.50–5.50 | Narrow forks bend toward the rim. Ambient detail darkens slightly. A thin inner band turns faster. | Bring the framing tighter or hold if the effect already fills the shot. | The image keeps contrast, character and scenery remain legible. |
| 5.50–6.20 | The outer disk folds inward. Streaks lengthen and converge. Stones vanish past the core boundary. | Tighten radius rapidly, preserving tangential movement. | Direction changes from orbit to collapse without popping. |
| 6.20–6.50 | The remaining point hangs for a brief near-still beat. | Settle the camera and reduce competing movement. | A visible pause separates contraction from release. |
| 6.50–7.20 | A thin shock front, directional light and fragments expand outward with layered delay. | Short recoil and restrained shake only in the selected camera mode. | The impact is readable even with flashes reduced. |
| 7.20–8.00 | Cracks cool, dust falls, embers fade. No permanent map changes. | Ease back to the normal view and hand control back. | No stuck camera, residual overrides, orphaned debris or pending events. |

Make these marker times editable. The default preview triggers on F or the equivalent test action. A gameplay cast keeps the camera under player control throughout. A cinematic version may direct only the caster's camera. Spectators see a coherent effect from other positions. If the game has an existing control stack, request control through its normal interface.

### Asset strategy

Plan an economical set of assets. One possible starting set is a dark core primitive, a shaped ring or band, one partial sweeping ribbon and a small collection of reusable pieces. Give those shapes detail via angular streak masks, a continuous rim, a broken inner ring, sparse radial scratches, wispy clouds, electric threads, dark rock detail, a restrained star flare, a narrow high-energy core, falling ember masks, a crack pattern and an expanding shockwave mask. Combine or omit assets where the design benefits. Do not force a particular texture or mesh count.

For controlled orbital motion, choose an orthonormal basis e1, e2 in the tilted disk plane, with normal n. An illustrative path is p(t) = center + r(t) × [cos(θ(t)) × e1 + sin(θ(t)) × e2] + h(t) × n. Animate radius with a smooth inward curve. Increase angular speed as radius shrinks, cap it before the center, and taper height into the disk. Give pieces seeded phase, scale, mass-like delay and spin. Integrate with a stable timebase. Avoid a division by zero at the center. Avoid giving all debris the same path or instantly reversing every velocity. This is stylized orbital choreography.

Show a distortion impression using moving background wisps, curved ribbons, stretched radial detail, controlled occlusion and subtle camera cues. Do not claim true background refraction or a custom runtime shader unless a supported technique actually samples the scene. Keep this distinction in the feature report.

### Capture and revision test

Capture a pre-cast baseline and samples around 0.4, 1.2, 2.0, 3.5, 5.0, 6.1, 6.35, 6.55, 6.9, 7.6 and 8.2 seconds. Use a clip centered on 5.5–7.2 s to judge anticipation, collapse and release. This is the full test set. Economy mode can sample a subset. Record actual times. Test cancellation during wind-up, orbit, collapse, impact and recovery. Verify that a second cast works immediately after teardown.

Then apply this follow-up.

> Keep the blue disk, camera path, character pose and impact time. Increase the apparent size of the black core. Make the debris orbit more slowly at first and get pulled in faster near the end. Add one final violet fork half a beat before release. Keep the explosion readable on a phone.

Show which curve keys and parameters changed, whether the reference locks still pass, which outputs were reused and a matched before/after comparison. Let “half a beat” resolve against the authored rhythm. If none exists, state an editable short lead time and avoid retiming the impact. Do not recreate the unaffected assets.

## 19. Other examples I should be able to type

These demonstrate natural language interaction once the relevant feature exists. Test each scene separately. Finish the first working build before expanding the example library.

### An existing weapon

> Use Flame VFX on my existing sword. Keep its mesh and materials. Draw narrow blue arcs from the guard to the tip while I charge. When I swing, pull a thin gold ribbon across the blade path. Finish with a crack of light on the contact marker and let the remaining strands drift away.

Success means the charge follows an equipped and moving weapon, the trail appears on the correct side, the impact is synchronized, the remaining particles detach cleanly and the sword is unchanged after removal.

### A summoned sword and two separate notes

> Make an enormous spectral sword above the target. Build a narrow teal spiral beneath it and let a broken gold dial rotate behind the guard. The sword should descend through three turns and strike a dark stone floor.

> The strike feels weak. Add more energy along the blade and a stronger ground response. Leave the existing sword shape and camera path alone.

> Make each revolution faster than the previous one. Keep exactly three turns and keep the same impact time.

Demonstrate timing by measuring consecutive revolution durations. For one concrete test, let a three-second spin take 1.4, 1.0 and 0.6 seconds for the respective revolutions, with a smooth monotone unwrapped angle through 0°, 360°, 720° and 1080°. The durations total three seconds. Match pose at impact. Confirm no mesh rebuild occurred for the speed-only edit.

### A frost chain

> Use Flame to make a frost chain launch from my left hand, arc around a target, lock into a ring and pull taut. Leave a rim of frost on the floor. Give me a cast I can call from my own combat code.

Keep visual sockets attached while the caster and target move. Make the chain read as linked geometry or an intentional cheaper representation. Preserve the snap and breakup on low quality. Emit a visual lock marker. Real grabbing and movement remain with my game.

### A large creature moving through water

> Use my rigged sea creature. Make a wave bulge before it breaches. Let droplets peel from the fins, make the body throw a wall of spray, then leave a rolling wake when it dives. I want an over-the-shoulder shot and a version with my normal camera.

Combine rig movement, a few deforming crests, flipbook spray, surface foam, delayed wake motion and localized lighting. Avoid a full ocean simulation. No downloaded creature or prebuilt landscape is assumed.

### A vehicle impact for Crash Cars for Cash

> Use Flame on a fast downhill collision. Sparks should scrape along the right side, a dusty cloud should lag behind the car, a few noncolliding pieces should tumble away and a short camera kick should depend on the severity of the impact. Keep it cheap on phones.

Accept a contact transform, surface normal, velocity, material category and normalized severity from an existing trusted game event. Clamp the input, keep the effect purely cosmetic, choose dust and sparks by material, rate-limit repeated scrape contacts and preserve the real vehicle state. Reuse impact-spray with additional layers instead of duplicating the whole system.

### A controlled cut and atmosphere

> A thin line crosses a suspended basalt disk, then the two halves separate and reveal a molten orange seam. Let the top half crumble while the lower half stays intact. Keep the room cool and dark and make the seam light nearby dust.

Use prepared pieces, delayed breakup, a short local light and a directionally consistent particle pass. Prove that removing the effect leaves the original environment as it was.

### A later Motion-only request

> Use Flame Motion to make my character hesitate, plant one foot, lift a heavy object with both hands, regain balance and set it down. I want a clean side view to judge the weight shift. No effects or forced gameplay movement.

This must work without importing the VFX feature library.

## 20. Implementation order, evidence and definition of done

Work in small, verifiable steps. Keep the following priorities even if you choose a slightly different file structure. Start immediately with milestone 0 and the impact fixture. When Studio is available, run a thin integration test as early as possible. Do not spend several weeks authoring spectacular assets before proving one can enter the target game.

| Milestone | Deliverable | Gate before claiming completion |
|---|---|---|
| 0. Reconnaissance | Repository and environment inventory, first-party reference checks, smallest useful package, runnable doctor | A clean shell can reproduce the report and distinguish missing capabilities |
| 1. Offline foundation | Project schema, stable IDs, timeline, per-tier compiler, two real CPU texture recipes, preview, first Luau output and tests | impact-spray works from a new directory, produces inspectable files, rejects invalid inputs, passes timing and cache tests |
| 2. First Studio round trip | Direct or Rojo test export, asset-free harness, F and code cast, cancellation and removal | A real Studio run shows the cast, console, post-cleanup baseline and a repeat cast. If blocked, leave this gate open and continue offline. |
| 3. Asset workers | Blender and Sculta adapters, import and validate, original sword or guard, generated custom texture and supplied model path | Real artifacts, before/after import checks and a measured comparison. Mark individual unavailable adapters pending. |
| 4. Fluid and texture pipeline | Calibrated atlas packer, shader bake, real smoke simulation and static fallback | Correct frame order, timing, playback and honest separation of synthetic tests from real bakes |
| 5. VFX depth | Lightning, attachments, ribbon movement and tearing, fracture preparation and atmospheric controls | Passing focused fixtures, degradation tests and evidence for each advertised capability |
| 6. Flagship | Collapsing black hole in gameplay and cinematic modes | Time-aligned captures, readable motion, controlled interruption, focused creative edit and verified mobile variant status |
| 7. Review and delivery | Structured author checks, optional blind review, rollback, upload dry run, reliable update and uninstall | Known bad revision loses, manual pins win, failed updates recover, unrelated game components survive |
| 8. Production VFX | Profiling, packaging, docs, sample integration, repeatability and real-device work | Verified test matrix with outstanding hardware and ownership gates explicitly listed |
| 9. Flame Motion | Fuller animation and choreography authoring on the existing timeline | Independent Motion example, integrated sword sequence and actual rig, control and synchronization checks |

Move the portions of later milestones needed by an earlier test forward. For example, implement basic capture and cleanup before the full review system. If Studio remains unavailable, progress with offline features, runtime contracts, sample packaging, simulated host tests and documentation. Never mark a Studio gate passed based on an offline result. Prioritize VFX first and reserve larger Motion development until the shared foundation and VFX runtime are established.

### Automated checks to include

- **Project and CLI** — Valid project, migrations, invalid field paths, unknown schema, duplicate keys or IDs, missing files, cyclic references, absolute and escaping paths, Unicode and spaces, invalid job data, interruption, low storage, safe retry and readable diagnostics.
- **Timeline** — Events at time zero, exact boundaries, skipped frames, low and high frame rates, negative offsets, a long pause, overlapping events, cancellation, loops, speed changes, catch-up after late arrival, two simultaneous instances and no duplicate impact. Compare Python and Luau on small shared golden fixtures.
- **Assets** — Known seed stability, variant independence, atlas arithmetic, calibration order, transparent padding, seam checks, loop continuity, all-empty alpha rejection, incompatible target, asymmetric axes, named socket preservation, missing Blender extension, failed worker, unsupported shader path and incomplete import.
- **Incremental builds** — Second identical build runs no expensive job. Change one tint, one angular curve, one seed, one mesh profile, one lighting setting and one camera. Verify a constrained invalidation set for each. A corrupted cached file should be detected and rebuilt safely.
- **Runtime** — Blank new place, dummy target, actual character, existing tool, death, reset, unequip, camera replaced, two cast priorities, disappearing streaming target, repeated F input, scripted cast, reduced motion, two players, remote duplication and cleanup of all transient effects.
- **Delivery** — No credentials in output, missing scopes, blocked upload folder, image and model mapping, denied ownership, pending operation, partial failure, reconnect, unchanged reinstall, custom user edit conflict, single-effect uninstall, preserved shared runtime, clean rollback and Studio Undo/Redo where supported.
- **Review** — Neutral filenames, no leaked implementation or prior score, missing media, mismatched capture angles, an inferior later revision, a lower-scoring user favorite, an unavailable independent session and budget exhaustion. Never invent review results.
- **Performance** — Cold versus warm, repeated casts, sustained attachment, concurrent casts, small screens, graphics-quality changes, forced memory fallback and on-device profiling. Separate expected budgets from measured values.

Use the repository's test runner and linting conventions. For a new project, reasonable defaults include pytest for the Python tooling, versioned validation fixtures, a Luau-capable test harness for portable logic, Studio tests for real Instances, StyLua and available Luau diagnostics, and optional Rojo build checks. Keep required tests lightweight. Mark capability-dependent integration tests with a reason. An entire integration suite being skipped does not count as an integration pass.

### First session deliverable

The minimum useful first session is a working offline path. I should be able to inspect the report, open the original generated images, view timed evidence of impact-spray, compare low and high settings, change one parameter, rerun a build, see cache reuse and inspect the Luau package and remaining mappings. Include a short quick start containing actually executed commands and artifact locations. Make the next Studio operation easy to reproduce when I get back to my computer.

If the repository already satisfies that minimum, verify it and continue with the next incomplete capability. If you cannot run a particular tool, implement and test the interface around it with a clearly marked fixture and leave the real execution gate open. A folder tree, an abstract interface or a success message without an artifact does not satisfy a milestone.

At each handoff summarize what I can run now, what I can see, where the files are, exactly which tests ran, what failed or is pending, what was assumed, what was reused, the next concrete implementation task and any decision genuinely needed from me. Keep this brief. Put the long evidence in project files.

## 21. Research map for implementation

Research baseline prepared 24 December 2026. These primary sources and project references anchor the decisions above. API surfaces and tool availability can change. Follow the current manual matching the installed version, inspect local tool schemas, and test the specific path you use. References to different Blender versions cover distinct concepts and do not require installing multiple releases. Keep source links in project notes for future verification. Links are technical references, not instructions to run remote installers.

### Agent integration and asset tools

- [Claude Code skills](https://code.claude.com/docs/en/skills) — project skill layout, supporting resources and loading only what a task needs.
- [Claude Code subagents](https://code.claude.com/docs/en/sub-agents) — verify separate context, inherited information, restricted capabilities and review setup before calling a review independent.
- [Codex skills](https://developers.openai.com/codex/skills/) — verify support for a repository entry such as `.agents/skills/flame/SKILL.md`. Keep the same canonical workflow across clients.
- [Sculta project and project-reported benchmarks](https://github.com/wrong-nebula/sculta) and [CLI reference](https://github.com/wrong-nebula/sculta/blob/main/docs/reference/cli.md) — inspect strict modeling, preview, units and export. Verify the checked-out release with local help.
- [Sculta releases](https://github.com/wrong-nebula/sculta/releases) — select and record a tested build. Treat the name Forma as historical.
- [Rojo v7 project format](https://rojo.space/docs/v7/project-format/) — confirm mapped paths, preservation of unknown instances and compatibility with the existing project version.

### Blender authoring

- [Command-line arguments](https://docs.blender.org/manual/en/5.1/advanced/command_line/arguments.html) — background execution, argument ordering, explicit Python worker and error exit code.
- [Curve to Mesh](https://docs.blender.org/manual/en/5.1/modeling/geometry_nodes/curve/operations/curve_to_mesh.html) — curves, profile-based sweeps and generated strips.
- [Cycles render baking](https://docs.blender.org/manual/en/5.0/render/cycles/baking.html) — UV targets, procedural maps and baking materials to images.
- [Fluid introduction](https://docs.blender.org/manual/en/5.0/physics/fluid/introduction.html), [physics baking](https://docs.blender.org/manual/en/latest/physics/baking.html) and [domain cache concepts](https://docs.blender.org/manual/en/4.4/physics/fluid/type/domain/cache.html) — distinguish simulated state from rendered output.
- [Film settings](https://docs.blender.org/manual/en/5.3/render/cycles/render_settings/film.html) and [animation rendering](https://docs.blender.org/manual/en/5.0/render/output/animation.html) — transparent backgrounds, image sequences and frame ranges.
- [Bisect](https://docs.blender.org/manual/en/latest/modeling/meshes/editing/mesh/bisect.html?highlight=bisect) and [Cell Fracture extension](https://extensions.blender.org/add-ons/cell-fracture/) — investigate supported cuts and offline fragment preparation. Check extension compatibility.

### Roblox Studio, packaging and ownership

- [Studio MCP](https://create.roblox.com/docs/studio/mcp) — instance selection, edit/play context, inspection, Luau, player input, screenshots and playtest video.
- [Open Cloud through Studio MCP](https://create.roblox.com/docs/studio/mcp-open-cloud) — user-managed scopes, approved folders, available operations and boundaries.
- [Importer](https://create.roblox.com/docs/studio/importer) and [modeling specifications](https://create.roblox.com/docs/art/modeling/specifications) — current formats, hierarchy, scale, settings and mesh requirements.
- [Open Cloud asset usage](https://create.roblox.com/docs/cloud/guides/usage-assets) — supported content for each asset type, async status, ownership and authentication.
- [ChangeHistoryService](https://create.roblox.com/docs/reference/engine/classes/ChangeHistoryService) and [recording operations](https://create.roblox.com/docs/reference/engine/enums/FinishRecordingOperation) — edit-time permissions and undo support.

### Roblox visuals, animation and hardware

- [Particle emitters](https://create.roblox.com/docs/effects/particle-emitters), [ParticleEmitter API](https://create.roblox.com/docs/reference/engine/classes/ParticleEmitter), [flipbook modes](https://create.roblox.com/docs/reference/engine/enums/ParticleFlipbookMode) and [flipbook layouts](https://create.roblox.com/docs/reference/engine/enums/ParticleFlipbookLayout) — lifetime, rate, layout, padding, animation behavior and memory constraints.
- [Beams](https://create.roblox.com/docs/effects/beams), [Beam API](https://create.roblox.com/docs/reference/engine/classes/Beam) and [Trails](https://create.roblox.com/docs/effects/trails) — flowing ribbons, attachment geometry and motion streaks.
- [Skin a simple mesh](https://create.roblox.com/docs/art/modeling/skin-a-simple-mesh), [EditableMesh](https://create.roblox.com/docs/reference/engine/classes/EditableMesh) and [AssetService](https://create.roblox.com/docs/reference/engine/classes/AssetService) — bending, positions, UV IDs, mesh creation, permissions and allocation failure.
- [Camera control](https://create.roblox.com/docs/workspace/camera), [animation events](https://create.roblox.com/docs/animation/events), [Animator](https://create.roblox.com/docs/reference/engine/classes/Animator) and [inverse kinematics](https://create.roblox.com/docs/animation/inverse-kinematics) — local framing, synchronization, track ownership and rig controls.
- [MicroProfiler](https://create.roblox.com/docs/performance-optimization/microprofiler) and [test on hardware](https://create.roblox.com/docs/performance-optimization/test-on-hardware) — frame time, memory and physical-device evidence.

## 22. Start building

I want a working toolkit I can direct from my existing coding agent. Respect the order of priorities. First prove one scene can be created, inspected, changed, replayed and removed. Then raise its visual quality and expand the creative range. Keep the results original and recoverable. Reuse proven tools for commodity operations. Spend the custom engineering on how the art moves, how the systems synchronize, how the agent sees the result, how I direct revisions and how safely it enters my game.

Begin by inspecting the repository and running the smallest useful capability checks. Give me your short assessment, implement the offline foundation and demonstrate impact-spray. Run the Studio round trip immediately if available. Continue with the next unfinished milestone while feasible. Keep evidence honest and report concrete files and results.
