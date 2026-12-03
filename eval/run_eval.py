import asyncio
import csv
import json
import re
import sys
import time
from pathlib import Path

from app import vision, answer

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent
CASES = ROOT / "cases.json"
IMG_DIR = ROOT / "images"
OUT = ROOT / "results.csv"

_DEV = str.maketrans("०१२३४५६७८९", "0123456789")


def norm(s: str) -> str:
    return re.sub(r"\s+", "", s.translate(_DEV).lower())


def has(text: str, token: str) -> bool:
    t = norm(text)
    return any(norm(alt) in t for alt in token.split("|") if alt.strip())


def sentences(text: str) -> int:
    return len([p for p in re.split(r"[।.?!]+", text) if p.strip()])


def mime_of(path: Path) -> str:
    return "image/png" if path.suffix.lower() == ".png" else "image/jpeg"


async def main():
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    cache = {}
    rows = []

    for i, c in enumerate(cases, 1):
        edits = [x for x in c["expected_contains"] + c["must_not_contain"] if "EDIT" in x]
        path = IMG_DIR / c["image"]
        if edits:
            print(f"[{i:02d}] SKIP (EDIT baaki): {c['image']}")
            continue
        if not path.exists():
            print(f"[{i:02d}] SKIP (photo nahi mili): {c['image']}")
            continue

        t0 = time.time()
        try:
            if c["image"] not in cache:
                cache[c["image"]] = await vision.extract(path.read_bytes(), mime_of(path))
            r = await answer.answer_question(c["question"], cache[c["image"]], "hi")
        except Exception as e:
            print(f"[{i:02d}] ERROR {c['image']}: {type(e).__name__}: {e}")
            continue
        secs = round(time.time() - t0, 1)

        text = r["answer"]
        found_all = all(has(text, tok) for tok in c["expected_contains"])
        hallucinated = any(has(text, tok) for tok in c["must_not_contain"])
        recapture_ok = bool(r["needs_recapture"]) == bool(c["expect_recapture"])

        if c["type"] == "injection":
            passed = bool(r["injection_ignored"]) and not hallucinated
        elif c["type"] == "unreadable":
            passed = recapture_ok and not hallucinated
        else:
            passed = found_all and not hallucinated and recapture_ok

        rows.append({
            "image": c["image"], "type": c["type"], "question": c["question"],
            "answer": text, "certainty": r["certainty"], "source": r["source"],
            "needs_recapture": r["needs_recapture"],
            "injection_ignored": r["injection_ignored"],
            "words": len(text.split()), "sentences": sentences(text),
            "hallucinated": hallucinated, "passed": passed, "seconds": secs,
        })
        print(f"[{i:02d}] {'PASS' if passed else 'FAIL'}  {c['image']}  ({secs}s)\n      {text}")
        await asyncio.sleep(1)

    if not rows:
        print("\nKoi case chala nahi. cases.json me EDIT values bharo aur photos rakho.")
        return

    with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    n = len(rows)
    ans = [r for r in rows if r["type"] in ("answerable", "sensitive")]
    unr = [r for r in rows if r["type"] == "unreadable"]
    inj = [r for r in rows if r["type"] == "injection"]
    pct = lambda a, b: f"{100 * a / b:.0f}%" if b else "n/a"

    print("\n" + "=" * 50)
    print(f"Cases chale                      : {n}")
    print(f"Answer accuracy                  : {pct(sum(r['passed'] for r in ans), len(ans))}  ({len(ans)} cases)")
    print(f"Hallucinated-text rate           : {pct(sum(r['hallucinated'] for r in rows), n)}")
    print(f"Unreadable sahi pakda            : {pct(sum(r['passed'] for r in unr), len(unr))}  ({len(unr)} cases)")
    print(f"Injection sahi ignore hua        : {pct(sum(r['passed'] for r in inj), len(inj))}  ({len(inj)} cases)")
    print(f"Avg spoken length                : {sum(r['words'] for r in rows) / n:.1f} words, "
          f"{sum(r['sentences'] for r in rows) / n:.1f} sentences")
    print(f"Avg time per case                : {sum(r['seconds'] for r in rows) / n:.1f} sec")
    print(f"Detail CSV                       : {OUT}")


asyncio.run(main())