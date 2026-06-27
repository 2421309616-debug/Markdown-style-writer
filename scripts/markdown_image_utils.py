"""Detect Markdown/HTML images and replace them with placeholders."""

import re
from dataclasses import dataclass


MARKDOWN_IMAGE_INLINE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+(?:\s+\"[^\"]*\")?)\)")
MARKDOWN_IMAGE_REFERENCE = re.compile(r"!\[([^\]]*)\]\[([^\]]+)\]")
REFERENCE_DEFINITION = re.compile(r"^\s*\[([^\]]+)\]:\s+(\S+)(?:\s+\"([^\"]*)\")?\s*$")
HTML_IMG = re.compile(r"<img\b[^>]*>", re.IGNORECASE)
HTML_IMG_ALT = re.compile(r'\balt=["\']([^"\']*)["\']', re.IGNORECASE)
HTML_IMG_SRC = re.compile(r'\bsrc=["\']([^"\']*)["\']', re.IGNORECASE)
FENCED_CODE = re.compile(r"```.*?```", re.DOTALL)
IMAGE_PLACEHOLDER = re.compile(r"\[待补充：图片(?:\s*-\s*([^\]]+))?\]")


@dataclass
class ImageEntry:
    kind: str
    line: int
    alt: str
    source: str
    section: str | None
    placeholder: str
    original: str

    def to_dict(self):
        return {
            "kind": self.kind,
            "line": self.line,
            "alt": self.alt,
            "source": self.source,
            "section": self.section,
            "placeholder": self.placeholder,
            "original": self.original,
        }


def parse_headings(lines):
    headings = []

    for index, line in enumerate(lines, start=1):
        match = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)

        if match:
            headings.append({
                "line": index,
                "title": match.group(2).strip(),
            })

    return headings


def section_at_line(headings, line_no):
    current = None

    for heading in headings:
        if heading["line"] <= line_no:
            current = heading["title"]
        else:
            break

    return current


def mask_fenced_code(text):
    return FENCED_CODE.sub(lambda match: " " * len(match.group(0)), text)


def build_placeholder(alt, index, section=None):
    alt = alt.strip()

    if alt:
        return f"[待补充：图片 - {alt}]"

    if section:
        return f"[待补充：图片 - {section} 第{index}张]"

    return f"[待补充：图片 - 第{index}张]"


def extract_html_img(line, line_no, section, index):
    match = HTML_IMG.search(line)

    if not match:
        return None

    tag = match.group(0)
    alt_match = HTML_IMG_ALT.search(tag)
    src_match = HTML_IMG_SRC.search(tag)
    alt = alt_match.group(1) if alt_match else ""
    source = src_match.group(1) if src_match else ""

    return ImageEntry(
        kind="html_img",
        line=line_no,
        alt=alt,
        source=source,
        section=section,
        placeholder=build_placeholder(alt, index, section),
        original=tag,
    )


def find_images(text):
    lines = text.splitlines()
    headings = parse_headings(lines)
    masked_lines = mask_fenced_code(text).splitlines()
    images = []
    reference_keys = set()

    for line_no, line in enumerate(masked_lines, start=1):
        section = section_at_line(headings, line_no)
        index = len(images) + 1

        for match in MARKDOWN_IMAGE_INLINE.finditer(line):
            alt = match.group(1)
            source = match.group(2).split()[0]
            images.append(ImageEntry(
                kind="markdown_inline",
                line=line_no,
                alt=alt,
                source=source,
                section=section,
                placeholder=build_placeholder(alt, index, section),
                original=match.group(0),
            ))
            index = len(images) + 1

        for match in MARKDOWN_IMAGE_REFERENCE.finditer(line):
            alt = match.group(1)
            ref_key = match.group(2)
            reference_keys.add(ref_key)
            images.append(ImageEntry(
                kind="markdown_reference",
                line=line_no,
                alt=alt,
                source=ref_key,
                section=section,
                placeholder=build_placeholder(alt, index, section),
                original=match.group(0),
            ))
            index = len(images) + 1

        html_image = extract_html_img(line, line_no, section, index)
        if html_image:
            images.append(html_image)

    for line_no, line in enumerate(lines, start=1):
        match = REFERENCE_DEFINITION.match(line)

        if not match:
            continue

        ref_key = match.group(1)

        if ref_key not in reference_keys:
            continue

        section = section_at_line(headings, line_no)
        images.append(ImageEntry(
            kind="reference_definition",
            line=line_no,
            alt=match.group(3) or "",
            source=match.group(2),
            section=section,
            placeholder="",
            original=line.strip(),
        ))

    return images


def replace_images_with_placeholders(text, images=None):
    if images is None:
        images = find_images(text)

    if not images:
        return text

    lines = text.splitlines()
    content_images = [image for image in images if image.kind != "reference_definition"]

    for image in sorted(content_images, key=lambda item: (item.line, -len(item.original)), reverse=True):
        line_index = image.line - 1
        line = lines[line_index]
        updated = line.replace(image.original, image.placeholder, 1)

        if updated.strip() == image.placeholder:
            lines[line_index] = image.placeholder
        else:
            wrapped = re.match(
                r"^\s*<[^>]+>\s*" + re.escape(image.placeholder) + r"\s*</[^>]+>\s*$",
                updated,
            )
            lines[line_index] = image.placeholder if wrapped else updated

    definition_lines = {
        image.line
        for image in images
        if image.kind == "reference_definition"
    }

    kept_lines = []

    for index, line in enumerate(lines, start=1):
        if index in definition_lines:
            continue
        kept_lines.append(line)

    cleaned = "\n".join(kept_lines)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()

    if cleaned:
        cleaned += "\n"

    return cleaned


def find_image_placeholders(text):
    lines = text.splitlines()
    headings = parse_headings(lines)
    masked_lines = mask_fenced_code(text).splitlines()
    placeholders = []

    for line_no, line in enumerate(masked_lines, start=1):
        section = section_at_line(headings, line_no)

        for match in IMAGE_PLACEHOLDER.finditer(line):
            alt = (match.group(1) or "").strip()
            placeholders.append(ImageEntry(
                kind="placeholder",
                line=line_no,
                alt=alt,
                source="",
                section=section,
                placeholder=match.group(0),
                original=match.group(0),
            ))

    return placeholders


def build_image_profile(text):
    images = find_images(text)
    content_images = [image for image in images if image.kind != "reference_definition"]

    if not content_images:
        content_images = find_image_placeholders(text)
    section_counts = {}

    for image in content_images:
        section = image.section or "文档开头"
        section_counts[section] = section_counts.get(section, 0) + 1

    return {
        "image_count": len(content_images),
        "has_images": bool(content_images),
        "section_image_counts": section_counts,
        "images": [image.to_dict() for image in content_images],
        "placeholder_format": "[待补充：图片 - 描述]",
        "generation_rule": (
            "Preserve the number and approximate placement of images from the source, "
            "but replace every image with a placeholder instead of copying URLs or paths."
        ),
    }
