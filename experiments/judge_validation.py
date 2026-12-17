"""Print agreement between the judge and experiments/labels/hand_labels.csv."""

from __future__ import annotations

from redteam.validation import report_text


def main() -> int:
    print(report_text(), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
