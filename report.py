"""Render a single self-contained HTML report from the committed, aggregate results."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def value(raw):
    if not raw:
        return None
    try:
        return float(raw) if "." in raw else int(raw)
    except ValueError:
        return raw


def read(name):
    with (ROOT / "results" / (name + ".csv")).open(encoding="utf-8", newline="") as f:
        return [{k: value(v) for k, v in row.items()} for row in csv.DictReader(f)]


def render():
    payload = {k: read(k) for k in ("grain", "line_audit", "cohorts")}
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    page = (ROOT / "web/template.html").read_text(encoding="utf-8")
    for tag, filename in [("__STYLE__", "style.css"), ("__SCRIPT__", "report.js")]:
        page = page.replace(tag, (ROOT / "web" / filename).read_text(encoding="utf-8"))
    return page.replace("__PAYLOAD__", encoded.replace("<", "\\u003c"))


def comparison(title, rows, color, ceiling):
    """Small, legible preview on the repository landing page."""
    image = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 924 240" role="img">',
             f'<title>{title}</title><rect width="924" height="240" rx="12" fill="#f3f6f6"/>',
             '<g font-family="Segoe UI, Microsoft YaHei, PingFang SC, sans-serif" fill="#142d3b">',
             f'<text x="28" y="42" font-size="22" font-weight="700">{title}</text>']
    for i, (label, value, value_label, detail) in enumerate(rows):
        y = 75 + 54 * i
        ink = color if i == 2 else "#587788"
        image += [
            f'<text x="28" y="{y+16}" font-size="18">{label}</text>',
            f'<rect x="204" y="{y}" width="375" height="18" rx="3" fill="#dfe7e8"/>',
            f'<rect x="204" y="{y}" width="{375*value/ceiling:.2f}" height="18" rx="3" fill="{ink}"/>',
            f'<text x="695" y="{y+17}" font-size="21" font-weight="700" text-anchor="end">{value_label}</text>',
            f'<text x="891" y="{y+16}" font-size="17" text-anchor="end" fill="#465e6b">{detail}</text>',
        ]
    return "\n".join(image + ["</g></svg>", ""])


def preview():
    total = [r for r in read("cohorts") if r["segment"] == "all" and r["period"] == "total"]
    rows = [(f'{r["horizon"]} 天复购率', r["mature_pct"], f'{r["mature_pct"]:.2f}%',
             f'{r["hits"]:,} / {r["eligible"]:,} 人') for r in total]
    return comparison("按各自观察期满的顾客计算复购率（条形范围 0–100%）", rows, "#007265", 100)


if __name__ == "__main__":
    out = ROOT / "docs" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(render(), encoding="utf-8", newline="\n")
    print(f"Built {out.relative_to(ROOT)}")
    (out.parent / "compare.svg").write_text(preview(), encoding="utf-8", newline="\n")
