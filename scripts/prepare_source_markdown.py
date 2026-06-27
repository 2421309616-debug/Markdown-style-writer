"""Screen source Markdown for ads, then output a cleaned file for style imitation."""

import argparse
import json
import sys
from pathlib import Path

from markdown_ad_detector import detect_ads, filter_ad_blocks


def read_text(path):
    return Path(path).read_text(encoding="utf-8")


def write_text(path, content):
    Path(path).write_text(content, encoding="utf-8")


def summarize_report(report):
    lines = [
        f"Detected ads: {'yes' if report['has_ads'] else 'no'}",
        f"Ad blocks: {report['ad_block_count']} / {report['total_blocks']}",
    ]

    for block in report["blocks"]:
        if not block["is_ad"]:
            continue

        label = block["title"] or block["block_type"]
        block_kind = block["block_type"]
        lines.append(
            f"- Lines {block['start_line']}-{block['end_line']}: "
            f"[{block_kind}] {label} (score={block['score']})"
        )

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Detect and remove advertising content from a source Markdown file."
    )
    parser.add_argument("input", help="Path to the source Markdown file")
    parser.add_argument(
        "--report",
        default="ad-report.json",
        help="Path to write the ad detection report JSON",
    )
    parser.add_argument(
        "--output",
        default="source-cleaned.md",
        help="Path to write the cleaned Markdown file",
    )
    parser.add_argument(
        "--audit-only",
        action="store_true",
        help="Only write the detection report; do not create cleaned Markdown",
    )
    parser.add_argument(
        "--section-threshold",
        type=int,
        default=50,
        help="Score threshold for marking a heading section as advertising",
    )
    parser.add_argument(
        "--paragraph-threshold",
        type=int,
        default=35,
        help="Score threshold for marking preamble or non-heading blocks as advertising",
    )

    args = parser.parse_args()
    text = read_text(args.input)

    report = detect_ads(
        text,
        section_threshold=args.section_threshold,
        paragraph_threshold=args.paragraph_threshold,
    )
    report["source_file"] = str(Path(args.input))

    write_text(args.report, json.dumps(report, ensure_ascii=False, indent=2))
    print(f"Ad report written to: {args.report}")
    print(summarize_report(report))

    if args.audit_only:
        return

    cleaned = filter_ad_blocks(text, report)

    if report["has_ads"] and not cleaned.strip():
        print(
            "Error: all content was classified as advertising. "
            "Review ad-report.json or lower the thresholds.",
            file=sys.stderr,
        )
        sys.exit(1)

    write_text(args.output, cleaned)
    print(f"Cleaned Markdown written to: {args.output}")

    if report["has_ads"]:
        print("Use the cleaned file for style analysis and imitation.")
    else:
        print("No advertising blocks detected. You may use the original source file.")


if __name__ == "__main__":
    main()
