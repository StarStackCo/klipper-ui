---
name: print-job
description: Slice a model for a StarStack S1 (the new production S1 or an old prototype) with OrcaSlicer, using the printer preset that matches that printer, check the G-code, upload it, queue it or start it. Use whenever a chat on this computer is asked to slice, print, send to the printer, queue or reprint something on an S1 (the new S1, the old prototype or any starstack-s1-<name> printer; always by hostname, never an IP), even when the request is about another project (e.g. "print the Saber parts").
---

# Printing on the StarStack S1

Source of this skill: `C:\Users\Sam\Documents\StarStack\klipper-ui\.claude\skills\print-job\SKILL.md`
(`~/.claude/skills/print-job/` is a junction to this folder, so every chat on this computer loads
this same file; D-119). Decisions:
`klipper-ui/docs/DECISIONS.md` D-089 (start G-code), D-106 (checks), D-107 (Orca profile), D-111
(job queue).

## Why this matters
The S1's start of print is the `PRINT_START` macro: filament and nozzle checks, heat soak, nozzle
clean, bed mesh with error handling, layer-shift logging. It only runs if the file was sliced with
the StarStack Orca profile. On 2026-11-03 a chat sliced two Saber files with a `machine.json` it
wrote itself (named "StarStack S1", but with a generic start G-code): they heated with plain
`M190`/`M104` and skipped every check. **Never write or edit printer, process or filament JSON by
hand, and never use an `.orca_printer` from Downloads. Use the repo profile.** Changing any setting
for a part needs Sam's OK first; see "Settings: ask first" below.

## Rules
- **Ask before starting a print, every time.** Say the file, material, time and plate, and wait for
  a yes. The user must confirm **the plate is clear** and **which filament is loaded**.
- Uploading without starting is fine when the user asked for the file to be on the printer.
- Queuing is fine when the user asked for that job next: it can't start without a tap on the
  touchscreen, so it needs no separate yes from chat (see step 4).
- **Ask the material, brand and colour before slicing** if the user hasn't said. The preset depends
  on them, and printed sizes differ by material, so a wrong guess can mean redoing the slice and
  the part sizes (a Saber plate was sliced as Matte PLA for a roll that was Hatchbox PETG).
- **Never delete files on the printer.** To replace a file, upload under the same name. If the
  material changes, use a new name that says so, and tell the user which old files not to print.
- Downloads of models need the user's permission (file, source, size), per chat.
- Show every command and its reply in chat (the `curl` calls below; `pi.sh` logs its own SSH).
- Home network only; never handle passwords or keys.
- **Slice for the printer it will run on.** If the user hasn't said which S1, or it isn't clear from
  the chat, ask before slicing. Never guess, and never send a file sliced for one printer to another.
- **Name the printer by hostname in every question and report** (`starstack-s1`,
  `starstack-s1-prototype`, `starstack-s1-<something>`). "The printer" or "the Pi" is not enough when
  more than one is in the house.
- **Before an upload, queue or start, ask whether another session is using that printer**, naming its
  hostname, e.g. "Is another session using starstack-s1 (or starstack-s1-<something>)?". Wait for the answer.

## 0. Which printer
A printer is its network name, not its address. The user gives every printer in the house a different
name: `starstack-s1`, `starstack-s1-prototype` or `starstack-s1-<something>` (the touchscreen name step,
D-183). Set `PRINTER=<hostname>`, `HOST=$PRINTER.local` and `PRESET` (from the table; the check below prints it), and use them in every step below.

| Hostname | Kind | Orca printer preset | Build volume |
|---|---|---|---|
| `starstack-s1-prototype`, or any name containing `prototype` | Old prototype | `StarStack S1 Prototype` | 180 x 175 x 164 mm |
| `starstack-s1`, or any other `starstack-s1-<name>` | Production S1 | `StarStack S1` | 180 x 180 x 180 mm |

Match the whole name: `starstack-s1` is the start of every other name, so it is only the printer named
exactly that. If the user's words don't give one exact hostname ("the S1", "the printer") and more than one
could be on the network, ask which. If the name is new to you, say what you assume (production or
prototype) and confirm before slicing.

`StarStack S1 Prototype` is stored in the repo as only its build volume on top of `StarStack S1`, so
it gets every other change made to the main preset. Processes and filaments are shared. A file sliced with
the wrong preset can run off the prototype's bed or stop short of the production S1's height.

Before slicing, and again before uploading or starting in a later chat, run
`bash C:/Users/Sam/Documents/StarStack/klipper-ui/scripts/printer-check.sh "$PRINTER"`.
It passes only when `$HOST` answers and reports that same hostname, and it prints the preset to use. On
anything else, stop and tell the user: the printer may be off, on another network, or its name may not
resolve from this PC. Don't switch to an address you remember; ask the user.

## 1. Slice with the repo profile
Orca: `C:\Program Files\OrcaSlicer\orca-slicer.exe`. Profile: `klipper-ui/config/s1/orca/`
(processes: `0.10mm Detail`, `0.20mm Balanced`, `0.20mm Strength`, `0.25mm Draft`; filaments:
`PLA`, `PETG`, `Hatchbox PLA`, `Hatchbox PETG`, `Overture PLA`, `Overture MATTE PLA`, `Silk PLA`,
`95A TPU`).

**Which process:** `0.20mm Balanced` by default. `0.20mm Strength` for parts that carry load,
especially in PETG. Say which one you used. `0.10mm Detail` and `0.25mm Draft` can be used
when they suit the part: tell Sam why and wait for a yes.

```bash
W="$TEMP/orcat/job1"   # short path: Orca fails on long Windows paths
python C:/Users/Sam/Documents/StarStack/klipper-ui/tools/orca_profile.py cli "$W" "0.20mm Balanced" "PLA" "High Temp Plate" "$PRESET"
"/c/Program Files/OrcaSlicer/orca-slicer.exe" --slice 0 --arrange 1 \
  --load-settings "$W/machine.json;$W/process.json" --load-filaments "$W/filament.json" \
  --outputdir "$W/out" model1.stl model2.stl
```
Gotchas (Orca CLI, last checked on 2.4.2):
- STEP files: the CLI only takes STL, OBJ and AMF. Convert first with
  `"/c/Program Files/Prusa3D/PrusaSlicer/prusa-slicer-console.exe" --export-stl --output part.stl part.step`
  (it reads the STEP's units, so a meter STEP comes out in mm; check the size).
- `--scale` errors: scale the STL yourself first (e.g. a model exported in meters needs ×1000).
- Some 3MF files crash the CLI: extract the meshes to STL and slice those.
- No thumbnails are made from the command line (the screen shows a file icon). Fine.
- Multi-color or multi-filament jobs: one `--load-filaments` entry per filament, `;`-separated.
- Check the plate fits the printer's build volume (step 0) and objects don't touch; `--arrange 1`
  places them.

### Settings: ask first
Sam, 2026-12-28 (replaces the open permission of 2026-11-03): use the preset as it is. To change
anything for a part (walls, infill, brim, supports, layer height), name the part, the setting and the
reason, and wait for a yes. Then:
- **Brims:** none by default. Propose one only for a part that really needs it (tall, tiny footprint),
  part by part, never for the whole plate. Sam peels every one off by hand.
- **Supports:** none by default. Reorient, split or redesign the part first. PETG supports are
  miserable to remove. If one can't be avoided, show where it touches and how a tool or fingers
  reach it to get it out. A support that can't be reached means the design is wrong.
  - **Build plate only** unless Sam's OK says otherwise. Set `support_on_build_plate_only` to `1` on the
    object every time: only `0.10mm Detail` has it on, the other three presets have it off.
  - **Pick the smallest support that works, and say which in the ask:**
    1. One or a few spots need it: **support enforcers** there, `support_type` `tree(manual)`. Only the
       enforced spots get support.
    2. Most overhangs need it, but some would print fine or trap the support: `tree(auto)` or
       `normal(auto)` with **support blockers** on those spots.
    3. Every overhang needs it: auto on the whole part, no modifiers.
  - `enable_support` must be `1` in all three. An enforcer with supports off does nothing.
  - **A normal enforcer ignores build plate only** and rests on the part. Use `tree(manual)`, which
    obeys it, or keep the enforcer clear of anything with the part below it.
  - Tree supports start on the plate but can lean in over the part, and stop short where they can't
    reach. After slicing, look at the support in the preview: where it starts, that it reaches the
    overhang, and that nothing else got any.
  - Enforcers and blockers are made like the solid infill zone below: a second body in the 3MF, with
    `subtype="support_enforcer"` or `"support_blocker"` and the support settings on the object.
    A 3MF written by hand needs `<metadata name="OrcaSlicer">` with the version, or the command line exits -24.
  - Tested in slices on 2026-12-28 (Orca 2.4.2 command line, Balanced, PLA), not in prints.
- **Solid infill:** only where it is needed, as a **mesh modifier** over that area, not a setting on
  the whole part. Draw the zone as a second body in the CAD script and put both in one 3MF, the zone
  as `<part subtype="modifier_part">` in `Metadata/model_settings.config` with `sparse_infill_density`
  100%, `sparse_infill_pattern` rectilinear and `infill_combination` 0 (Orca won't slice 100% with it
  on). Slice the 3MF in place of the STLs. The command line refuses a project whose `post_process` is
  `[""]`: set it to `[]` in `Metadata/project_settings.config`. Working example, re-sliced 2026-12-28:
  `Documents/Claude/starstack-cad-parts/printer_part_suggestions/frame_corner_bracket/v2_solid_zones/`.

Approved changes go in as **Orca object settings**, never by editing the preset JSON. The presets stay exactly as the repo has them, so `PRINT_START` and the check are
unaffected, and opening the job in Orca shows the changes on each object in the object list instead
of as a modified preset. Only set what differs from the preset. From the command line, list the
parts in an assemble list instead of passing STLs:
```json
{"plates": [{"plate_name": "black", "need_arrange": true, "objects": [
  {"path": "grip_core.stl", "count": 1, "filaments": [1],
   "print_params": {"wall_loops": "6", "sparse_infill_density": "40%",
                    "brim_type": "outer_only", "brim_width": "6"}}]}]}
```
```bash
"/c/Program Files/OrcaSlicer/orca-slicer.exe" --slice 0 \
  --load-settings "$W/machine.json;$W/process.json" --load-filaments "$W/filament.json" \
  --load-assemble-list "$W/assemble.json" --outputdir "$W/out" --export-3mf job.gcode.3mf
```
- Values are strings, as in the preset JSON. `need_arrange: true` places the parts.
- Orca names each object after the path it was given, so copy the STLs into `$W` and use bare file
  names (`grip_core.stl` becomes `grip_core_1`, where a full path would become the object's name).
- Then run the step 2 check as usual. Example: `Documents/Claude/Verdigris Relic Saber/slice/slice.py`.

## 2. Check the G-code (must say OK)
```bash
python C:/Users/Sam/Documents/StarStack/klipper-ui/tools/orca_profile.py check "$W/out/plate_1.gcode"
```
It needs a `PRINT_START ... MATERIAL= NOZZLE= PRINTER="<preset>"` line and a repo printer preset.
OK alone isn't enough: the `printer` line it prints must be the preset for the target printer
(step 0). NOT OK, or the wrong preset, means slice again with step 1; never patch the G-code by hand.
Put the printer in the file name for prototype files (`<name> <material> proto.gcode`).
Rename the file to something readable (`<name> <material>.gcode`, e.g. `Saber hilt PETG.gcode`).

## 3. Look at the printer
```bash
curl -s "http://$HOST:7125/printer/objects/query?print_stats=state,filename&save_variables"
curl -s http://$HOST:7125/server/job_queue/status
```
- `print_stats.state`: `printing`/`paused` = busy; `complete`/`cancelled`/`standby` = free (but the
  plate may still hold the last print).
- `save_variables.variables.loaded_material`: the filament the printer thinks is loaded. If it
  differs from the file's, tell the user (the printer will also stop and ask). It only holds the
  material type (`PLA`, `PETG`), not the colour or brand, so the user has to confirm the roll.

## 4. Upload, then queue or start
Upload only (always safe):
```bash
curl -s -F "file=@$W/out/Saber hilt PETG.gcode" http://$HOST:7125/server/files/upload
```
The reply says `create_file` even when it replaced an existing file. To confirm a replacement,
compare the size and time in `/server/files/list?root=gcodes`.
- **Printer busy and the user wants it next:** add it to the queue. It never starts by itself; the
  touchscreen asks "Plate is clear, start" when the current print ends (D-111).
  `curl -s -X POST "http://$HOST:7125/server/job_queue/job?filenames=Saber%20hilt%20PETG.gcode"`
- **Printer free, the user said start, plate clear, right filament:**
  `curl -s -X POST "http://$HOST:7125/printer/print/start?filename=Saber%20hilt%20PETG.gcode"`
- Don't use `print=true` on the upload: on a free printer it starts at once, without the
  questions above.

### Using the queue
- Tell the user what's queued and that they start it on the touchscreen. Check with
  `/server/job_queue/status` after adding.
- **Only queue a job behind one on the same roll.** The printer only knows the material type, not
  the colour, so a prompt could print a job in the wrong colour after a swap. If the next job needs
  another roll, keep it out of the queue and ask before starting it once the roll is changed.
- **Take out anything no longer wanted.** A job left in the queue is offered at the end of the next
  print, and a tap starts it. `<id>` is the `job_id` from the status reply.
  `curl -s -X DELETE "http://$HOST:7125/server/job_queue/job?job_ids=<id>"`
- **Starting a queued job from chat:** take it out of the queue first, then use `print/start`, so it
  can't run twice.
- The queue lives in Moonraker's memory: a Moonraker restart or power cut empties it.

## 5. After starting
Report the file, the estimated time and that `PRINT_START` is running (`gcode_macro PRINT_START`
`stage` goes filament → material → bed → nozzle → home → clean → cool → soak → mesh → final, then
empty). `print_stats.state` reads `paused` while heating; that's normal if `stage` is set and
`display_status.message` shows the heating. If the print stops at the start, the touchscreen shows
why (error card, D-105).
