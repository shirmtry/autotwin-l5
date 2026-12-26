# AutoTwin L5

Digital twins for automatic vehicles and driving research in simulation only. L5 describes the research goal. This project makes no autonomy-level or safety certification claim.

## Chạy trên máy cá nhân

Cài Git, uv và Python 3.11. Dùng Node.js 24 khi có giao diện web. Trong thư mục gốc, chạy các lệnh sau trên PowerShell hoặc một shell POSIX.

```sh
uv run python scripts/install_hooks.py
uv run python scripts/check.py
uv run python scripts/check.py --fast
```

Lệnh đầy đủ kiểm tra những thành phần đã triển khai và ghi rõ từng mục còn thiếu bằng SKIPPED. Hook chạy lệnh đầy đủ trước khi đẩy lên main. Mọi bước kiểm tra diễn ra trên máy. Docker là tùy chọn.

## Local development

The commands above use the committed Python lockfile. The full gate includes lint, format, type checks, tests, the data compiler and available application checks. Fast mode validates the entire linked inventory so a change cannot collide with an untouched record. To build just the SQLite and JSON catalogue, run `uv run python -m tools.build`. Generated paths are `build/autotwin.sqlite` and `web/public/generated/`.

Read the [record contract](schema/CONTRACT.md), [reference design brief](docs/reference-design.md), [plan](PLAN.md) and [measured progress](STATUS.md). The [Apache-2.0 licence](LICENSE) applies to project code and original designs. External sources retain their own terms.
