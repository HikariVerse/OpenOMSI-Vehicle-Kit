# OpenOMSI Vehicle Kit

[简体中文](README.md) · [Production modules](start/changes.md) · [CLI reference](tools/README.md) · [Licensing](LICENSING.md)

| K9B · Boarding | NJL6108EVF · Second batch |
|:---:|:---:|
| ![K9B at a platform](showcase/k9b-boarding.jpg) | ![Second-batch electric bus](showcase/evf-front.png) |

A workshop for building, inspecting and preparing bus mods for OpenOMSI. Two electric bus projects exposed different problems. K9B connected the mesh pipeline to actual game observations. NJL6108EVF added two production batches, mechanically constrained doors and operational diagnostics. Here we share the reusable code, decisions and failure cases. The full bus projects, game and playable vehicle packages are separate.

**Status** · The source techniques have a production history. Chapters 20–23 include offline checks with a [scope and results summary](evidence/service-record.json). Other extracted APIs and end-to-end installations still require validation. Historical evidence describes the earlier projects. The detailed handbook is primarily in Chinese.

## Handover and release workflow

Start with [the release checklist](manual/26-cab-release.md), [instrument redraw](manual/24-instruments.md) and [dynamic plates](manual/25-plates.md). The revised [B7/B8 announcement guide](manual/22-announcements.md) counts original HOF entries. A timetable change and a microphone edge can both advance the cursor. Doors do not advance it. Run `python -B -X utf8 tools/test_handover.py` for synthetic examples. The [candidate report](evidence/rc110.json) distinguishes vehicle checks from simulator validation. The earlier service record predates the cursor and wiper changes.

## Follow a service through the vehicle

The [fictional line 17 depot](examples/lesson-17.hof) separates displayed Chinese names from stop IDs and sound filenames. Follow the [native text, K++ and RD24 displays](manual/20-signs.md), [IBIS route and timetable control](manual/21-ibis.md) and [announcement events](manual/22-announcements.md). A [wiper repair guide](manual/23-wipers.md) covers stagger, clearance, overlapping sweeps and rain audio.

Run `python -B -X utf8 tools/test_transit.py` for synthetic controls. Use [service_check.py](tools/service_check.py) to audit multiple script prefixes per bus and [signs.py](examples/signs.py) with Pillow to inspect your own bitmaps. Keep the exercise outside the game installation. It includes no artwork, recordings or real map data.

## Choose a starting point

- **Explore** · Download the repository, extract it and open `index.html` locally. The reader works offline. Explore the [reading map](start/map.md), [failure index](issues/README.md) and [evidence guide](evidence/README.md).
- **Build** · Try a small part in an isolated project. The [request button example](examples/component.py) builds three rigid objects, exports them and emits a configuration fragment. It requires Blender and a new output folder.
- **Work with an agent** · Give it the repository, target variant, reference locations and intended outcome. Use the [brief](start/prompt.md) and [workflow](agent/06-workflow.md). Ask it to track measurements, estimates, evidence and untested features separately. Keep the game install and published builds read-only.

```powershell
python -B -X utf8 tools/workshop.py init Study01 ../Study01
python -B -X utf8 examples/mechanism.py ../Door01
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P examples/component.py -- ../Post01
```

Run these from the repository root. Initialization creates project records. The second command emits door macros, constants, bindings and a sampling table. The third uses a disposable background scene. None creates a complete bus.

## Trace a part through production

```python
from production.geometry import Scene
from production.parts import rail

post = Scene().part("Post", inside=True)
rail(post, "steel", "clamp", [(0, 0, 0), (0, 0, .72), (.3, 0, .72)])
print(post.key, len(post.faces))
```

| Stage | Reusable code | Supply for your vehicle |
|---|---|---|
| Shape | [Surface lofts](production/surfaces.py), [seats and grips](production/parts.py), [tubes](production/geometry.py) | Sections, scale, joint locations and clearance |
| Finish | [Material maps](production/finish.py), [contact shadows](production/contact.py), [Blender bridge](production/author.py) | Art, fonts and licensed textures |
| Assemble | [O3D](production/meshio.py), [CFG binding](production/config.py), [batch merge](production/pipeline.py) | Draw order, host variables, base tree and dependencies |
| Animate | [Constraints](production/motion.py), [door macros](production/doors.py), [dynamics](production/dynamics.py), [audio](examples/sound_layers.py) | Timing observations, calibration, triggers and mixing |
| Observe | [Passenger traces](production/capture.py), [interference](production/interference.py), [frame comparisons](production/frames.py), [performance](production/performance.py) | Authorized engine, route, inputs, cameras and acceptance criteria |
| Deliver | [Release ledger](tools/handoff.py), [file overlays](tools/overlay_check.py) | Approval, attribution and clean installation checks |

| Sight lines · K9B | Instrument display · NJL6108EVF |
|:---:|:---:|
| ![K9B cab](showcase/k9b-cab.png) | ![NJL6108EVF cab](showcase/evf-cab.png) |

A useful first diagnosis is an open door with no boarding. Check the mesh, entrance signal and actual destination independently. In the [archived comparison](evidence/evf.md), two runs ended with zero boardings. Only one had six people approach the bus. The final count alone hid the bug.

The base CLI uses CPython 3.11+. Historical references used openOMSI 0.3.62 and 0.3.64 and Blender 5.2.1 LTS. Optional image, audio and geometry paths use Pillow, NumPy, SciPy, SoundFile and optionally Numba. Private desktop capture requires Windows and pywin32. See [dependencies and acknowledgements](NOTICE.md) and [contributing](CONTRIBUTING.md). Vehicle-specific profiles, rigs, sources and production builds are private.

## Rights

Original code and code examples use [MIT](LICENSE). Original manuals, technical diagrams, flow charts, teaching models and general sample assets use [CC BY 4.0](LICENSE-DOCS.md). Vehicle showcase images are **All Rights Reserved** with limited permission for credited non-commercial project introductions, community sharing and technical exchange. Credit HikariVerse, link the original project and never claim authorship or imply endorsement. [Image terms](showcase/RIGHTS.md) · [Path-level scope](LICENSING.md). Third-party rights remain unchanged. These grants exclude the two full vehicle models, private production projects and future mods.
