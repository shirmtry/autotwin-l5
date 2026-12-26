# Reference design brief

Both vehicles are original, finite educational designs. Their engineering values, geometry, circuits and torque assignments describe this simulation only. Never use them as service instructions. The physical origin is on the ground below the geometric centre. The x axis points forward, y left and z up. Dimensions and offsets use metres. Component masses include installed consumables at the declared condition.

| Parameter | Aster S | Vela E |
| --- | --- | --- |
| Vehicle key | ref-sedan | ref-suv |
| Body | Sedan | SUV |
| Propulsion | Inline-four gasoline engine, torque converter AT, front drive | Battery electric, one fixed reduction stage |
| Envelope target, length × width × height (m) | 4.58 × 1.80 × 1.46 | 4.72 × 1.91 × 1.69 |
| Wheelbase (m) | 2.70 | 2.86 |
| Independent mass target (kg) | 1,440 | 2,100 |

## What counts as complete

- The bill of materials defines a finite assembly in git. Each component has a place in the tree, an attachment method, a material, a position, a size and a mass. Each threaded joint includes the installed hardware, specification and design torque. Show each mounting position individually. Nonthreaded clips have an explicit type, dimensions and location. Treat bonded, welded, cast and sealed parts as documented manufactured units. Identify purchased units and the extent of internal detail. Include harness and device masses exactly once.
- Both vehicles include body, chassis, suspension, steering, brakes, wheels and tyres, transmission, driveline, cooling, low voltage, lights, HVAC, interior, restraint systems, driver assistance and infotainment. The sedan also needs engine, fuel and exhaust. The SUV needs traction motor, high-voltage storage and BMS.
- Each circuit describes its endpoints down to connector pin and wire. Name the spare positions and explain them. Model supply, protective devices, switching and return, then distinguish power from data lines. Include CAN, LIN and Automotive Ethernet with original message and signal definitions. Traceable control redundancy is part of the design, with independent supply and computation for the fallback path. Keep every real vehicle interface isolated.
- Each design module must implement a deterministic generator with a `--check` mode. Verify the exact inventory, all relationships, the mass target within 5%, branch current and ampacity, voltage drop, power headroom and source labels. The test suite must detect removal of a declared component even if the remaining mass is within tolerance. Publish all evidence and boundary conditions.
- Coverage counts evidence records. The reference label on every record describes authorship. Completeness additionally requires the independent inventories and checks above. A 100% reference label alone does not demonstrate a buildable car, OEM coverage or safety certification.

## Separation from production vehicles

OEM entries have their own identifiers, public evidence and a market. Leave an unavailable field empty and make the gap visible. There is no mapping from a VIN to an invented vehicle part, wire or dynamic parameter. The simulator requires an explicit design with mass, geometry, braking, drive and steering limits. Never run a real model with silently substituted design data.
