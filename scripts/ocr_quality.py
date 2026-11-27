"""CER/WER OCR-страницы и сохранность дореформенных букв."""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

OLD_LETTERS = "ѣіѳѵѫѧѯѱѕѡѥѩѭ"


def edit_distance(a: list[str] | str, b: list[str] | str) -> int:
    if len(a) < len(b):
        a, b = b, a
    previous = list(range(len(b) + 1))
    for i, item_a in enumerate(a, start=1):
        current = [i]
        for j, item_b in enumerate(b, start=1):
            cost = 0 if item_a == item_b else 1
            current.append(
                min(
                    current[j - 1] + 1,
                    previous[j] + 1,
                    previous[j - 1] + cost,
                )
            )
        previous = current
    return previous[-1]


def normalize_space(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def cer(reference: str, hypothesis: str) -> float:
    ref = normalize_space(reference)
    hyp = normalize_space(hypothesis)
    if not ref:
        return 0.0
    return edit_distance(ref, hyp) / len(ref)


def wer(reference: str, hypothesis: str) -> float:
    ref = normalize_space(reference).split()
    hyp = normalize_space(hypothesis).split()
    if not ref:
        return 0.0
    return edit_distance(ref, hyp) / len(ref)


def old_letter_stats(reference: str, hypothesis: str) -> dict:
    ref_counts = Counter(ch.lower() for ch in reference if ch.lower() in OLD_LETTERS)
    hyp_counts = Counter(ch.lower() for ch in hypothesis if ch.lower() in OLD_LETTERS)
    total_ref = sum(ref_counts.values())
    total_hyp = sum(hyp_counts.values())
    return {
        "reference": dict(ref_counts),
        "hypothesis": dict(hyp_counts),
        "reference_total": total_ref,
        "hypothesis_total": total_hyp,
        "preserved_ratio": round(total_hyp / total_ref, 3) if total_ref else None,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference", required=True, help="вручную набранная страница")
    parser.add_argument("--hypothesis", required=True, help="результат OCR")
    args = parser.parse_args()

    reference = Path(args.reference).read_text(encoding="utf-8")
    hypothesis = Path(args.hypothesis).read_text(encoding="utf-8")

    result = {
        "cer": round(cer(reference, hypothesis), 4),
        "wer": round(wer(reference, hypothesis), 4),
        "old_letters": old_letter_stats(reference, hypothesis),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))

    if result["cer"] > 0.05:
        print("\nCER выше 5%: страницу в ручную правку или другой OCR-движок.")
    preserved = result["old_letters"]["preserved_ratio"]
    if preserved is not None and preserved < 0.9:
        print("Дореформенные буквы теряются: для цитат нужен OCR, который их сохраняет.")


if __name__ == "__main__":
    main()
