import argparse
import json
import re
from pathlib import Path
from statistics import mean

from markdown_image_utils import build_image_profile


def read_text(path):
    return Path(path).read_text(encoding="utf-8")


def count_chinese_chars(text):
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def split_paragraphs(text):
    blocks = re.split(r"\n\s*\n", text.strip())
    paragraphs = []

    for block in blocks:
        stripped = block.strip()

        if not stripped:
            continue

        if stripped.startswith("#"):
            continue

        if stripped.startswith(("-", "*", "+", ">")):
            continue

        if re.match(r"^\d+\.", stripped):
            continue

        if stripped.startswith("```"):
            continue

        paragraphs.append(stripped)

    return paragraphs


def parse_headings(lines):
    headings = []

    for index, line in enumerate(lines, start=1):
        match = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)

        if match:
            level = len(match.group(1))
            title = match.group(2).strip()

            headings.append({
                "line": index,
                "level": level,
                "title": title
            })

    return headings


def build_sections(text, headings):
    lines = text.splitlines()
    sections = []

    for i, heading in enumerate(headings):
        start_line = heading["line"]
        end_line = headings[i + 1]["line"] - 1 if i + 1 < len(headings) else len(lines)

        content_lines = lines[start_line:end_line]
        content = "\n".join(content_lines).strip()

        sections.append({
            "title": heading["title"],
            "level": heading["level"],
            "start_line": start_line,
            "end_line": end_line,
            "line_count": max(end_line - start_line, 0),
            "char_count": count_chinese_chars(content),
            "paragraph_count": len(split_paragraphs(content)),
            "list_item_count": len(re.findall(r"(?m)^\s*(-|\*|\+|\d+\.)\s+", content)),
            "table_row_count": len(re.findall(r"(?m)^\s*\|.*\|\s*$", content))
        })

    return sections


def analyze_markdown(text):
    lines = text.splitlines()
    headings = parse_headings(lines)
    paragraphs = split_paragraphs(text)

    heading_level_counts = {}

    for heading in headings:
        level = str(heading["level"])
        heading_level_counts[level] = heading_level_counts.get(level, 0) + 1

    paragraph_lengths = [count_chinese_chars(p) for p in paragraphs]

    list_item_count = len(re.findall(r"(?m)^\s*(-|\*|\+|\d+\.)\s+", text))
    table_row_count = len(re.findall(r"(?m)^\s*\|.*\|\s*$", text))
    blockquote_count = len(re.findall(r"(?m)^\s*>", text))
    code_block_count = len(re.findall(r"```", text)) // 2
    image_profile = build_image_profile(text)

    sections = build_sections(text, headings)

    profile = {
        "document_overview": {
            "total_lines": len(lines),
            "total_chinese_chars": count_chinese_chars(text),
            "heading_count": len(headings),
            "paragraph_count": len(paragraphs),
            "list_item_count": list_item_count,
            "table_row_count": table_row_count,
            "blockquote_count": blockquote_count,
            "code_block_count": code_block_count,
            "image_count": image_profile["image_count"]
        },
        "heading_profile": {
            "levels_used": sorted(list(heading_level_counts.keys())),
            "level_counts": heading_level_counts,
            "headings": headings
        },
        "paragraph_profile": {
            "average_chinese_chars": round(mean(paragraph_lengths), 2) if paragraph_lengths else 0,
            "min_chinese_chars": min(paragraph_lengths) if paragraph_lengths else 0,
            "max_chinese_chars": max(paragraph_lengths) if paragraph_lengths else 0
        },
        "section_profile": sections,
        "image_profile": image_profile,
        "writing_habit_inference": infer_writing_habits(
            headings,
            paragraphs,
            list_item_count,
            table_row_count,
            blockquote_count,
            code_block_count,
            image_profile["image_count"]
        ),
        "generation_guidance": generate_guidance(
            heading_level_counts,
            paragraph_lengths,
            list_item_count,
            table_row_count,
            image_profile
        )
    }

    return profile


def infer_writing_habits(
    headings,
    paragraphs,
    list_item_count,
    table_row_count,
    blockquote_count,
    code_block_count,
    image_count
):
    habits = []

    if len(headings) >= 8:
        habits.append("The document uses many headings and has a clearly segmented structure.")
    elif len(headings) >= 3:
        habits.append("The document uses a moderate number of headings.")
    else:
        habits.append("The document has a simple heading structure.")

    if paragraphs:
        avg_len = mean([count_chinese_chars(p) for p in paragraphs])

        if avg_len <= 80:
            habits.append("Paragraphs are generally short and easy to scan.")
        elif avg_len <= 180:
            habits.append("Paragraphs are medium length with explanatory detail.")
        else:
            habits.append("Paragraphs are long and information-dense.")

    if list_item_count >= 10:
        habits.append("The document frequently uses lists to organize information.")
    elif list_item_count > 0:
        habits.append("The document occasionally uses lists.")

    if table_row_count >= 3:
        habits.append("The document uses tables for structured comparison or summary.")

    if blockquote_count > 0:
        habits.append("The document uses blockquotes for reminders, notes, or emphasis.")

    if code_block_count > 0:
        habits.append("The document contains code blocks or fenced examples.")

    if image_count >= 3:
        habits.append("The document uses multiple images to support explanations.")
    elif image_count > 0:
        habits.append("The document occasionally uses images for illustration.")

    return habits


def generate_guidance(
    heading_level_counts,
    paragraph_lengths,
    list_item_count,
    table_row_count,
    image_profile
):
    guidance = []

    if "1" in heading_level_counts:
        guidance.append("Use one top-level title with `#`.")

    if "2" in heading_level_counts:
        guidance.append("Use `##` headings as the main document sections.")

    if "3" in heading_level_counts:
        guidance.append("Use `###` headings for subsections under major sections.")

    if paragraph_lengths:
        avg_len = mean(paragraph_lengths)
        guidance.append(f"Keep paragraph length close to about {round(avg_len)} Chinese characters when possible.")

    if list_item_count > 0:
        guidance.append("Use bullet or numbered lists in a similar proportion to the example.")

    if table_row_count > 0:
        guidance.append("Use Markdown tables where the example relies on tabular structure.")

    if image_profile.get("has_images"):
        guidance.append(
            "Keep the same number and approximate placement of images as the example, "
            "but replace every image with a placeholder such as `[待补充：图片 - 描述]`."
        )
        guidance.append("Do not copy image URLs, file paths, or HTML `<img>` tags from the source.")

    guidance.append("Preserve the example's structural rhythm, but replace the actual content with target-specific material.")

    return guidance


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", help="Path to the example Markdown file")
    parser.add_argument("--output", default="style-profile.json", help="Path to output JSON profile")

    args = parser.parse_args()

    text = read_text(args.input)
    profile = analyze_markdown(text)

    Path(args.output).write_text(
        json.dumps(profile, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"Style profile written to: {args.output}")


if __name__ == "__main__":
    main()