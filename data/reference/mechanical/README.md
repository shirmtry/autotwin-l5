# Aster S • Thiết kế cơ khí tham chiếu

Aster S là xe mô phỏng do dự án thiết kế. Mỗi chi tiết, bu lông, vít, đai ốc và kẹp là một bản ghi riêng có tọa độ, kích thước và khối lượng. Giá trị lực siết do dự án chọn chỉ phục vụ mô phỏng. Không áp dụng cho sửa chữa hay chế tạo xe thật.

Bản M1 dùng thân sedan bốn cửa, động cơ xăng 1,8 lít bốn xi lanh thẳng hàng đặt ngang, hộp số tự động sáu cấp có biến mô và dẫn động cầu trước. Mục tiêu khối lượng là 1.440 kg, có 45 lít xăng, các chất lỏng vận hành và không có người ngồi. Tổng tính từ chi tiết là 1.400,748 kg, sai lệch 2,725833%. Mô hình động lực học dùng khối lượng mục tiêu. Các khối 3D mô tả vị trí và kích thước bao, không đủ để kiểm tra khe hở hay độ bền.

## Regeneration and independent checks

From the repository root, run the following commands. The first writes the UTF-8 Git source. The second verifies it byte for byte without writing. The tests exercise single-fastener removal, detached, duplicated and oversized hardware, changed torque, wheel geometry and mass.

~~~sh
uv run python -m data.reference.mechanical.generate
uv run python -m data.reference.mechanical.generate --check
uv run python -m pytest -q data/reference/mechanical
~~~

The generator serializes one record per line to keep diffs readable. To modify a design, change its named module, review the independent per-system count manifest in `inspection.py`, regenerate the JSON, inspect the mass delta and test the full paired catalogue. Avoid editing generated files by hand. The separate system counts catch a missing fastener even when the parent still has other bolts and the total mass remains inside tolerance.

## Scope and geometry

The origin lies on the ground under the geometric centre. Coordinates are in metres, ordered forward, left and up. The front and rear axles lie at ±1.35 m, the wheel centre lines at ±0.78 m and each tyre radius is 0.32 m. All twenty wheel bolts occupy distinct locations on five-point circles of radius 57 mm. Every component envelope stays inside 4.58 × 1.80 × 1.46 m. Each fastener overlaps the envelope of the part it attaches to. Block envelopes can overlap other components, particularly nested fluids, bearings, tyres and valve gear. These tests do not establish a collision-free CAD assembly or validate torque and materials for manufacture.

Structural adhesives, welds, swaged connections, press fits, bearing seats, integral locking tabs and contained fluids have an explicit joint method. Hardware records describe the removable fasteners in this assembly definition. Threaded holes and welded-in threaded bosses or studs belong to their host piece. Panel clips have no thread, property class or tightening torque. Standardized mounting patterns use the designated face of the part envelope. Locations are design coordinates and do not determine procedures for servicing physical vehicles.

## Bill of materials at M1

Counts cover 19 systems, 59 assemblies, 306 parts and 666 individual fasteners. The 1,440 kg target was fixed in the [design brief](../../../docs/reference-design.md) before part construction. The catalogue adds no balancing mass. Hardware contributes to each system total. Fuel contributes 33.3 kg at the design density of 0.740 kg/L.

| System | Parts | Fasteners | kg |
| --- | ---: | ---: | ---: |
| Body and glazing | 47 | 139 | 231.934 |
| Chassis | 24 | 36 | 325.168 |
| Suspension | 26 | 60 | 92.688 |
| Wheels and tyres | 16 | 20 | 84.396 |
| Brakes | 28 | 24 | 57.864 |
| Steering | 7 | 15 | 22.995 |
| Engine | 57 | 75 | 119.766 |
| Automatic transmission | 14 | 27 | 72.100 |
| Final drive | 7 | 0 | 25.150 |
| Fuel | 6 | 15 | 49.527 |
| Exhaust | 5 | 14 | 27.802 |
| Cooling | 7 | 13 | 20.706 |
| Low voltage | 9 | 41 | 51.599 |
| Lighting | 4 | 12 | 11.196 |
| HVAC | 5 | 21 | 26.151 |
| Interior | 24 | 90 | 147.844 |
| Restraints | 10 | 34 | 20.381 |
| Driver assistance | 7 | 18 | 7.225 |
| Infotainment | 3 | 12 | 6.256 |
| **Total** | **306** | **666** | **1,400.748** |

## Scope of supplied units

The assembly boundary includes purchased modules. An airbag cassette includes its inflator and textile. Hub bearings, brake modulators, CV joints, the starter-generator, oil pump, catalytic converter, torque converter, planetary sets, wet clutch packs, HVAC module, electronic controllers, sensors and actuators are supplier units. Their internal hardware, conductors, chips and seals stay inside their declared mass. The engine exposes individual cylinders, pistons, connections, spark plugs, injectors, coils and valves. Field wiring ends at the equipment connectors. Local wiring inside sealed units belongs to those units.

The single `m_loom` line owns the mass of both independent power branches, network wiring, plugs, crimp contacts, grounds and wrapping. Each `m_distribution_a` or `m_distribution_b` owns its fuses, relays and splices. Other field devices map to individual mechanical parts by `details.part` in the electrical design. Software, bus descriptions, messages and signals add no mass. Keep the mechanical and electrical sources paired when building the public catalogue.

A 100% reference label measures record provenance for this educational design. It cannot demonstrate physical manufacturability, service completeness, safety certification or coverage of a production vehicle.
