"""Detect advertising or promotional content in Markdown documents."""

import re
from dataclasses import dataclass, field


HEADING_AD_KEYWORDS = [
    r"广告",
    r"推广",
    r"赞助",
    r"商业合作",
    r"合作推广",
    r"好物推荐",
    r"种草",
    r"福利领取",
    r"免费领取",
    r"限时优惠",
    r"课程推荐",
    r"扫码关注",
    r"关注我们",
    r"关注公众号",
    r"加群",
    r"加微信",
    r"带货",
    r"软广",
    r"优惠码",
    r"领券",
    r"购买链接",
    r"试听报名",
    r"文末福利",
    r"文末广告",
]

CONTENT_AD_PATTERNS = [
    r"关注.{0,10}公众号",
    r"扫码.{0,15}(关注|领取|进群|加|下载)",
    r"点击.{0,8}(链接|下方|这里|按钮).{0,10}(购买|报名|领取|下载)",
    r"限时.{0,6}(优惠|折扣|秒杀|特价|活动)",
    r"免费领取",
    r"优惠券",
    r"立即购买",
    r"原价\s*[:：]?\s*\d+",
    r"现价\s*[:：]?\s*\d+",
    r"下单即",
    r"包邮",
    r"淘口令",
    r"复制.{0,8}口令",
    r"affiliate",
    r"utm_source",
    r"返利",
    r"佣金链接",
    r"专属优惠",
    r"私信领取",
    r"添加客服微信",
    r"识别二维码",
    r"长按识别",
    r"文末福利",
    r"文末广告",
    r"赞助商",
    r"本内容由?.{0,6}赞助",
]

AD_LINK_PATTERNS = [
    r"taobao\.com",
    r"tb\.cn",
    r"jingdong\.com",
    r"jd\.com",
    r"3\.cn",
    r"yangkeduo\.com",
    r"pinduoduo",
    r"affiliate",
    r"click\.alibaba",
    r"union\.jd",
    r"u\.jd\.com",
    r"s\.click\.taobao",
    r"mp\.weixin\.qq\.com/s\?",
]

MARKER_PATTERNS = [
    r"<!--\s*ad\s*-->",
    r"<!--\s*广告\s*-->",
    r"<!--\s*sponsor\s*-->",
    r"\[广告\]",
    r"\[推广\]",
    r"\[赞助\]",
]


@dataclass
class AdMatch:
    kind: str
    pattern: str
    text: str
    line: int | None = None


@dataclass
class AdBlock:
    block_type: str
    start_line: int
    end_line: int
    title: str | None
    score: int
    matches: list[AdMatch] = field(default_factory=list)
    is_ad: bool = False

    def to_dict(self):
        return {
            "block_type": self.block_type,
            "start_line": self.start_line,
            "end_line": self.end_line,
            "title": self.title,
            "score": self.score,
            "is_ad": self.is_ad,
            "matches": [
                {
                    "kind": match.kind,
                    "pattern": match.pattern,
                    "text": match.text,
                    "line": match.line,
                }
                for match in self.matches
            ],
        }


def parse_headings(lines):
    headings = []

    for index, line in enumerate(lines, start=1):
        match = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)

        if match:
            headings.append({
                "line": index,
                "level": len(match.group(1)),
                "title": match.group(2).strip(),
            })

    return headings


def build_sections(text, headings):
    lines = text.splitlines()
    sections = []

    for i, heading in enumerate(headings):
        start_line = heading["line"]
        end_line = headings[i + 1]["line"] - 1 if i + 1 < len(headings) else len(lines)
        content = "\n".join(lines[start_line - 1:end_line]).strip()

        sections.append({
            "title": heading["title"],
            "level": heading["level"],
            "start_line": start_line,
            "end_line": end_line,
            "content": content,
        })

    return sections


def split_preamble(text, headings):
    lines = text.splitlines()

    if not headings:
        return {
            "start_line": 1,
            "end_line": len(lines),
            "content": text.strip(),
        }

    first_heading_line = headings[0]["line"]

    if first_heading_line <= 1:
        return None

    content = "\n".join(lines[: first_heading_line - 1]).strip()

    if not content:
        return None

    return {
        "start_line": 1,
        "end_line": first_heading_line - 1,
        "content": content,
    }


def find_pattern_matches(text, patterns, kind, base_line=1):
    matches = []

    for pattern in patterns:
        for found in re.finditer(pattern, text, flags=re.IGNORECASE):
            line = base_line + text[: found.start()].count("\n")
            snippet = found.group(0).strip()

            if len(snippet) > 80:
                snippet = snippet[:77] + "..."

            matches.append(AdMatch(kind=kind, pattern=pattern, text=snippet, line=line))

    return matches


def score_heading(title):
    matches = find_pattern_matches(title, HEADING_AD_KEYWORDS, "heading_keyword")
    score = 60 if matches else 0
    return score, matches


def split_line_range_into_blocks(lines, start_line, end_line):
    blocks = []
    current_start = None
    current_lines = []

    for index in range(start_line - 1, end_line):
        line = lines[index]
        line_no = index + 1

        if not line.strip():
            if current_lines:
                blocks.append({
                    "start_line": current_start,
                    "end_line": line_no - 1,
                    "content": "\n".join(current_lines),
                })
                current_lines = []
                current_start = None
            continue

        if current_start is None:
            current_start = line_no
        current_lines.append(line)

    if current_lines:
        blocks.append({
            "start_line": current_start,
            "end_line": end_line,
            "content": "\n".join(current_lines),
        })

    return blocks


def score_body_text(text, base_line=1):
    matches = []
    score = 0

    marker_matches = find_pattern_matches(text, MARKER_PATTERNS, "marker", base_line=base_line)
    if marker_matches:
        matches.extend(marker_matches)
        score += 80

    content_matches = find_pattern_matches(text, CONTENT_AD_PATTERNS, "content_pattern", base_line=base_line)
    if content_matches:
        matches.extend(content_matches)
        score += min(20 * len(content_matches), 60)

    link_matches = find_pattern_matches(text, AD_LINK_PATTERNS, "ad_link", base_line=base_line)
    if link_matches:
        matches.extend(link_matches)
        score += min(25 * len(link_matches), 50)

    markdown_links = re.findall(r"\[([^\]]+)\]\(([^)]+)\)", text)
    for anchor, url in markdown_links:
        if re.search(r"(购买|领取|优惠|报名|下载|关注)", anchor):
            score += 15
            matches.append(AdMatch(kind="promo_link_text", pattern="markdown_link", text=anchor))

        for pattern in AD_LINK_PATTERNS:
            if re.search(pattern, url, flags=re.IGNORECASE):
                score += 20
                matches.append(AdMatch(kind="ad_link", pattern=pattern, text=url))
                break

    return score, matches


def score_text(text, heading_title=None):
    heading_score = 0
    heading_matches = []

    if heading_title:
        heading_score, heading_matches = score_heading(heading_title)

    body_score, body_matches = score_body_text(text)
    return heading_score + body_score, dedupe_matches(heading_matches + body_matches)


def dedupe_matches(matches):
    seen = set()
    unique = []

    for match in matches:
        key = (match.kind, match.pattern, match.text, match.line)
        if key in seen:
            continue
        seen.add(key)
        unique.append(match)

    return unique


def analyze_line_range(
    lines,
    start_line,
    end_line,
    block_type,
    paragraph_threshold,
    title=None,
    parent_section=None,
):
    blocks = []

    if title is not None:
        heading_score, heading_matches = score_heading(title)

        if heading_score >= 60:
            blocks.append(AdBlock(
                block_type=block_type,
                start_line=start_line,
                end_line=end_line,
                title=title,
                score=heading_score,
                matches=dedupe_matches(heading_matches),
                is_ad=True,
            ))
            return blocks

    body_start = start_line + 1 if title is not None else start_line
    body_end = end_line

    if body_start > body_end:
        return blocks

    for chunk in split_line_range_into_blocks(lines, body_start, body_end):
        score, matches = score_body_text(chunk["content"], base_line=chunk["start_line"])
        blocks.append(AdBlock(
            block_type="paragraph" if title is not None else block_type,
            start_line=chunk["start_line"],
            end_line=chunk["end_line"],
            title=parent_section or title,
            score=score,
            matches=dedupe_matches(matches),
            is_ad=score >= paragraph_threshold,
        ))

    return blocks


def detect_ads(text, section_threshold=50, paragraph_threshold=35):
    lines = text.splitlines()
    headings = parse_headings(lines)
    blocks = []

    preamble = split_preamble(text, headings)
    if preamble:
        blocks.extend(analyze_line_range(
            lines,
            preamble["start_line"],
            preamble["end_line"],
            block_type="preamble",
            paragraph_threshold=paragraph_threshold,
        ))

    for section in build_sections(text, headings):
        heading_score, heading_matches = score_heading(section["title"])

        if heading_score >= section_threshold:
            blocks.append(AdBlock(
                block_type="section",
                start_line=section["start_line"],
                end_line=section["end_line"],
                title=section["title"],
                score=heading_score,
                matches=dedupe_matches(heading_matches),
                is_ad=True,
            ))
            continue

        blocks.append(AdBlock(
            block_type="section",
            start_line=section["start_line"],
            end_line=section["end_line"],
            title=section["title"],
            score=heading_score,
            matches=dedupe_matches(heading_matches),
            is_ad=False,
        ))

        blocks.extend(analyze_line_range(
            lines,
            section["start_line"],
            section["end_line"],
            block_type="paragraph",
            paragraph_threshold=paragraph_threshold,
            title=section["title"],
            parent_section=section["title"],
        ))

        section_paragraphs = [
            block for block in blocks
            if block.block_type == "paragraph" and block.title == section["title"]
        ]

        if section_paragraphs and all(block.is_ad for block in section_paragraphs):
            for block in blocks:
                if block.block_type == "section" and block.title == section["title"]:
                    block.is_ad = True
                    break

    ad_blocks = [block for block in blocks if block.is_ad]

    return {
        "has_ads": bool(ad_blocks),
        "ad_block_count": len(ad_blocks),
        "total_blocks": len(blocks),
        "section_threshold": section_threshold,
        "paragraph_threshold": paragraph_threshold,
        "blocks": [block.to_dict() for block in blocks],
    }


def filter_ad_blocks(text, detection_result):
    lines = text.splitlines()
    remove_ranges = []

    for block in detection_result["blocks"]:
        if not block["is_ad"]:
            continue

        if block["block_type"] == "section" and block["start_line"] != block["end_line"]:
            remove_ranges.append((block["start_line"], block["end_line"]))
            continue

        remove_ranges.append((block["start_line"], block["end_line"]))

    if not remove_ranges:
        return text

    remove_ranges.sort()
    merged = [remove_ranges[0]]

    for start, end in remove_ranges[1:]:
        last_start, last_end = merged[-1]
        if start <= last_end + 1:
            merged[-1] = (last_start, max(last_end, end))
        else:
            merged.append((start, end))

    kept_lines = []

    for index, line in enumerate(lines, start=1):
        if any(start <= index <= end for start, end in merged):
            continue
        kept_lines.append(line)

    cleaned = "\n".join(kept_lines)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()

    if cleaned:
        cleaned += "\n"

    return cleaned
