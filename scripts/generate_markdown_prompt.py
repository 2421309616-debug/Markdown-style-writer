import argparse
import json
from pathlib import Path


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def format_headings(headings):
    lines = []

    for heading in headings:
        prefix = "#" * heading["level"]
        lines.append(f"{prefix} {heading['title']}")

    return "\n".join(lines)


def format_section_summary(sections):
    lines = []

    for section in sections:
        indent = "  " * max(section["level"] - 1, 0)
        lines.append(
            f"{indent}- Level {section['level']}: {section['title']} "
            f"({section['char_count']} Chinese chars, "
            f"{section['paragraph_count']} paragraphs, "
            f"{section['list_item_count']} list items, "
            f"{section['table_row_count']} table rows)"
        )

    return "\n".join(lines)


def format_image_summary(image_profile):
    if not image_profile.get("has_images"):
        return "源文档未检测到图片。"

    lines = [
        f"- 图片总数：{image_profile.get('image_count', 0)}",
        f"- 占位符格式：{image_profile.get('placeholder_format', '[待补充：图片 - 描述]')}",
        "- 各章节图片分布：",
    ]

    for section, count in image_profile.get("section_image_counts", {}).items():
        lines.append(f"  - {section}：{count} 张")

    lines.append("- 原文图片位置：")

    for image in image_profile.get("images", []):
        section = image.get("section") or "文档开头"
        lines.append(
            f"  - 第 {image.get('line')} 行（{section}）："
            f"建议占位符 `{image.get('placeholder')}`"
        )

    return "\n".join(lines)


def build_prompt(profile, target_title, target_context):
    overview = profile.get("document_overview", {})
    heading_profile = profile.get("heading_profile", {})
    paragraph_profile = profile.get("paragraph_profile", {})
    sections = profile.get("section_profile", [])
    image_profile = profile.get("image_profile", {})
    habits = profile.get("writing_habit_inference", [])
    guidance = profile.get("generation_guidance", [])

    headings = heading_profile.get("headings", [])

    prompt = f"""你是一名擅长 Markdown 文档仿写和结构迁移的写作助手。

请根据一份示例 Markdown 文档的结构分析结果，生成一份新的 Markdown 文档。

# 目标文档

{target_title}

# 目标背景

{target_context}

# 示例文档结构画像

## 整体统计

- 总行数：{overview.get("total_lines", 0)}
- 中文字符数：{overview.get("total_chinese_chars", 0)}
- 标题数量：{overview.get("heading_count", 0)}
- 段落数量：{overview.get("paragraph_count", 0)}
- 列表项数量：{overview.get("list_item_count", 0)}
- 表格行数：{overview.get("table_row_count", 0)}
- 引用块数量：{overview.get("blockquote_count", 0)}
- 代码块数量：{overview.get("code_block_count", 0)}
- 图片数量：{overview.get("image_count", 0)}

## 标题层级

- 使用的标题层级：{", ".join(heading_profile.get("levels_used", []))}
- 各层级数量：{json.dumps(heading_profile.get("level_counts", {}), ensure_ascii=False)}

## 原文标题结构

{format_headings(headings)}

## 段落习惯

- 平均中文字符数：{paragraph_profile.get("average_chinese_chars", 0)}
- 最短段落中文字符数：{paragraph_profile.get("min_chinese_chars", 0)}
- 最长段落中文字符数：{paragraph_profile.get("max_chinese_chars", 0)}

## 章节分布

{format_section_summary(sections)}

## 图片占位要求

{format_image_summary(image_profile)}

## 写作习惯推断

{chr(10).join(f"- {habit}" for habit in habits)}

## 生成建议

{chr(10).join(f"- {item}" for item in guidance)}

# 生成要求

1. 输出完整、有效的 Markdown 文档。
2. 模仿示例文档的结构、标题层级、章节节奏和内容分布。
3. 模仿写作习惯，但不要复制原文具体内容。
4. 根据目标文档主题替换学校、地点、事项、对象和说明。
5. 不要编造真实政策、电话号码、网址、日期、收费标准等官方信息。
6. 对缺失的事实信息，使用 `[待补充：具体信息]` 形式保留占位符。
7. 若源文档包含图片，在对应位置使用 `[待补充：图片 - 描述]` 占位符，保持图片数量与大致位置一致。
8. 不要复制源文档中的图片链接、本地路径或 HTML `<img>` 标签。
9. 保持文档面向新生，语气清晰、友好、实用。
10. 只输出 Markdown 正文，不要额外解释。
"""

    return prompt


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("profile", help="Path to style-profile.json")
    parser.add_argument("--target-title", required=True, help="Title of the target Markdown document")
    parser.add_argument(
        "--target-context",
        default="用户希望生成一份结构和写作习惯类似的新 Markdown 文档。",
        help="Brief context for the target document"
    )
    parser.add_argument("--output", default="generation-prompt.md", help="Path to output prompt file")

    args = parser.parse_args()

    profile = read_json(args.profile)
    prompt = build_prompt(profile, args.target_title, args.target_context)

    Path(args.output).write_text(prompt, encoding="utf-8")

    print(f"Generation prompt written to: {args.output}")


if __name__ == "__main__":
    main()