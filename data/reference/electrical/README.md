# Electrical design and test limits

The Aster S is an original, finite teaching model. All values, pin assignments, colors, wire cuts and protection limits are project design choices marked `reference`. They are unsuitable for servicing or building a vehicle. No real network interfaces, frame identifiers, packet encoders or actuation commands are defined here.

## Reproduction

Run from the repository root.

```sh
uv run python -m data.reference.electrical.generate --check
uv run python -m pytest data/reference/electrical -q
uv run python -m tools.build
```

Edit the inventory in [design.py](design.py) and run the first command without `--check` to write the source JSON. Each conductor is one record with two separate, occupied pin records. The generator checks exact bytes, including sealed unused positions. The builder requires a matching mechanical file for every published harness. It calls the circuit solver on the actual JSON before publishing. When the BOM is present the generator also verifies that each physical record has a mechanical mass owner and every cut reaches the straight-line span between its device centres. The check does not simulate clips, bend radius, routing through barriers or manufacturing tolerances.

## Scope and boundaries

- Source devices are sealed battery and power-management units represented as ECUs. Their protected outputs have independent source-side electronic limits recorded as `limit_a` on each feeder. This accounts for the length upstream of the branch fuse. The main pack operates at a nominal 13.6 V, 135 A limit. The independent reserve operates at 12.8 V, 50 A limit. All voltages here are prescribed model inputs. Charging hardware inside the supply assembly, starting transients and battery depletion are outside this steady-state case. The regulator record represents its sensing and supervisory load.
- One branch contains a limited pack output, a fuse, an optional smart relay, a splice, one or more smart loads and a dedicated star return wired back to its source. Each relay takes coil current from its input, switches the load and returns the coil through a separate pin. The relay includes an internal LIN interface. A star terminal mounts at the corresponding distribution panel. Every feed, outgoing conductor, return and network segment has a cut length, cross-section, color and physical pin pair. One sealed body-controller cavity is intentionally unused.
- Individual devices are sealed units at their harness interfaces. Device-internal wiring, local output stages, embedded sensors inside sealed products and printed traces are outside this harness. The engine controller includes its local engine electronics. Smart lamp and wiper assemblies include their own power electronics. The protection and switch hardware belongs to the mechanical distribution panels. Ground terminals, plugs, pins and wires belong to the mechanical loom. Other devices link to their own mechanical parts via `details.part`. Mass is counted only in the mechanical BOM.
- Primary motion control, steering and brake boost use channel A. Separate computation, steering, brake boost, a diagonal wheel-speed pair and the IMU use B. Both sources are loaded simultaneously in the budget. There is no assumed transfer of unused capacity between channels. Separate networks link the two control paths internally within their own rail. Mechanical common causes, switchover delays and independence under real faults remain unproven.
- Ordered bus members describe adjacent connector pairs. Intermediate devices have internally joined pass-through contacts. CAN and Automotive Ethernet use matching lengths for the two lines, LIN uses one data line and its existing common electrical reference. Ethernet links are point-to-point. Network transceivers are locally limited to 0.1 A per conductor and included in the device loads. The model supplies original status messages and logical signals with units. It does not model physical line impedance, timing, electromagnetic compatibility or frame-level conformance.

## DC calculation

The project sets a static current limit for each conductor size. No external wire ampacity standard is claimed.

| Area (mm²) | 0.35 | 0.5 | 1 | 1.5 | 2.5 | 4 | 6 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Limit (A) | 3 | 5 | 8 | 12 | 18 | 27 | 35 |

For this warm-conductor model use ρ = 0.021 Ω·mm²/m and R = ρL/A. For every powered segment compute drop IR and loss I²R. Shared trunk and return current is the simultaneous downstream sum. After the split each device pair carries its own current. Relay coils draw 0.10 A and contribute to source current and the shared return. Every load and coil terminal is checked against a maximum loop drop of 5% of the source voltage. A fuse must carry simultaneous branch current and its rating must be at or below the ampacity of every associated power wire, including its return. The feed limit must also protect the feeder. Relay rating must cover the branch fuse. No contact resistance, inrush, detailed temperature rise, fuse clearing time or short-circuit energy is simulated.

Per-source power is voltage times simultaneous current. Published `metrics.electrical.channels` reports each supply's capacity, consumption and headroom. The summed watt values include wire losses. Summed amperes are for inventory reporting only. For per-branch IDs, loads, fuse ratings, loop drops and device terminal voltages inspect `metrics.electrical.circuits`. Power and thermal limits remain independent per channel. [Mutation tests](test_harness.py) include a hand calculation of shared and return paths, energy conservation, insufficient source capacity, undersized wires, cross-connections and unmatched network pairs.
