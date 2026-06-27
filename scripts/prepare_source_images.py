"""Replace source Markdown images with placeholders before style imitation."""

import argparse
import json
from pathlib import Path

from markdown_image_utils import build_image_profile, find_images, replace_images_with_placeholders


def read_text(path):
    return Path(path).read_text(encoding="utf-8")


def write_text(path, content):
    Path(path).write_text(content, encoding="utf-8")


def summarize_report(profile):
    lines = [
        f"Images found: {profile['image_count']}",
    ]

    for image in profile["images"]:
        section = image["section"] or "文档开头"
        lines.append(
            f"- Line {image['line']} [{image['kind']}] in {section}: "
            f"{image['placeholder']}"
        )

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Replace images in a source Markdown file with placeholders."
    )
    parser.add_argument("input", help="Path to the source Markdown file")
    parser.add_argument(
        "--report",
        default="image-report.json",
        help="Path to write the image inventory report JSON",
    )
    parser.add_argument(
        "--output",
        default="source-with-image-placeholders.md",
        help="Path to write the Markdown file with image placeholders",
    )
    parser.add_argument(
        "--audit-only",
        action="store_true",
        help="Only write the image report; do not create placeholder Markdown",
    )

    args = parser.parse_args()
    text = read_text(args.input)
    profile = build_image_profile(text)
    profile["source_file"] = str(Path(args.input))

    write_text(args.report, json.dumps(profile, ensure_ascii=False, indent=2))
    print(f"Image report written to: {args.report}")
    print(summarize_report(profile))

    if args.audit_only:
        return

    if not profile["has_images"]:
        write_text(args.output, text if text.endswith("\n") else text + "\n")
        print(f"No images found. Copied source to: {args.output}")
        return

    images = find_images(text)
    placeholder_text = replace_images_with_placeholders(text, images)
    write_text(args.output, placeholder_text)
    print(f"Placeholder Markdown written to: {args.output}")
    print("Use this file for style analysis and imitation.")


if __name__ == "__main__":
    main()
