# Catalogue coverage · Độ phủ dữ liệu

Run `uv run python -m reports.inventory` to refresh this report. Percentages count one vehicle identity, each declared node and each explicit gap. An unavailable system or electrical category counts once because the number of missing components is unknown. More source links never inflate the score. See the [coverage definition](../schema/CONTRACT.md#validation-and-reporting).

Tỷ lệ tính theo bản ghi và từng nhóm dữ liệu còn thiếu. 100% reference chỉ mô tả nguồn gốc của thiết kế đã khai báo. Các tỷ lệ này không đo số linh kiện thực tế của xe thương mại.

| Vehicle ID and evidence | Make | Model | Year | Trim | Market | Gearbox | Verified % | Reference % | Estimated % | Unknown % | Gaps |
| --- | --- | --- | ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| [ref-sedan](<https://github.com/shirmtry/autotwin-l5/tree/main/data/reference/mechanical>) | AutoTwin | Aster S | 2026 | 1.8 6AT | Virtual | AT | 0.00 | 100.00 | 0.00 | 0.00 | 0 |

## Reference inventory · Thiết kế tham chiếu

Counts include individually located fasteners, spare pins with explicit reasons and wires between named connector pins. Device mass is counted only in mechanical parts. See the [design boundary](../docs/reference-design.md).

| Design | Systems | Assemblies | Parts | Fasteners | Devices | Connectors | Pins | Wires | Buses | Messages | Signals |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ref-sedan | 19 | 59 | 306 | 666 | 86 | 86 | 337 | 168 | 9 | 40 | 40 |

| Design | Target kg | BOM kg | Error % | Circuits | Wire m | Load W | Available W | Headroom W | Highest drop % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ref-sedan | 1440 | 1400.748 | 2.726 | 17 | 294.54 | 1658.03 | 2476.00 | 817.97 | 3.71 |

Power figures use the stated design load case. Combined capacity does not imply that energy can be shared between independent rails. See the [electrical analysis](../data/reference/electrical/) for the individual circuit assumptions.
