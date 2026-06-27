---
name: markdown-style-writer
description: Analyze the structure, formatting, and writing habits of an example Markdown document, then create a new Markdown document in a similar style. Use when the user provides a Markdown sample and asks Codex to imitate its structure, tone, heading hierarchy, content distribution, paragraph rhythm, list usage, table usage, or formatting patterns for another topic.
---

# Markdown Style Writer

## Goal

Create new Markdown documents by studying the structure, formatting, and writing habits of a provided example Markdown document.

## Workflow

1. Identify the example Markdown file and the target document topic.
2. Confirm whether the user provided enough factual material for the target document.
3. Run `scripts/prepare_source_markdown.py` on the example file to detect and remove advertising content.
4. If ads were removed, use the cleaned Markdown file as the style source; otherwise use the original file.
5. Run `scripts/prepare_source_images.py` on the chosen source file to inventory images and replace them with placeholders.
6. Use the placeholder Markdown file as the style source for analysis and imitation.
7. Run `scripts/analyze_markdown_style.py` on the placeholder source file.
8. Read the generated style profile.
9. Run `scripts/generate_markdown_prompt.py` with the style profile and target topic.
10. Read the generated prompt.
11. Generate the target Markdown document according to the prompt.
12. Verify that the output follows the example structure without copying original content.
13. Replace uncertain factual details with placeholders.
14. Verify that every source image position uses a placeholder instead of a real image URL or path.

## Style Transfer Rules

- Imitate structure, not exact content.
- Preserve similar heading depth and section rhythm.
- Keep paragraph length close to the example when appropriate.
- Use lists, tables, blockquotes, and other Markdown elements in similar proportions.
- Match the writing tone, such as formal, friendly, instructional, beginner-friendly, or administrative.
- Adapt names, places, policies, examples, and scenarios to the new target topic.
- Do not copy distinctive sentences, examples, slogans, or institution-specific content from the source document.
- Do not reproduce advertising, sponsorship, coupon, affiliate, or promotional blocks from the source document.
- Do not copy image URLs, local image paths, or HTML image tags from the source document.
- Replace every source image with a placeholder such as `[待补充：图片 - 描述]` in the generated document.
- Do not invent specific real-world policies, phone numbers, official dates, fees, addresses, URLs, office names, or deadlines unless the user provides them.
- If the target document requires factual accuracy, ask the user for source material or clearly mark uncertain content as placeholders.

## Script Workflow

Before style analysis, screen the source Markdown for advertising or promotional content.

```bash
python scripts/prepare_source_markdown.py input.md --report ad-report.json --output source-cleaned.md
```

The ad report should describe:

- Whether advertising content was detected
- Which sections or line ranges were flagged
- Match reasons such as promo headings, coupon language, affiliate links, or ad markers
- The score threshold used for each block

If `has_ads` is `true`, analyze and imitate `source-cleaned.md` instead of the original file. If no ads are found, continue with the original source file.

Use `--audit-only` when you only need the detection report and do not want to write a cleaned file yet.

Before style analysis, replace source images with placeholders.

```bash
python scripts/prepare_source_images.py source-cleaned.md --report image-report.json --output source-for-style.md
```

The image report should describe:

- Total image count in the source document
- Image type such as Markdown inline, reference-style, or HTML `<img>`
- Line number and section for each image
- Recommended placeholder text for each image position

Always analyze and imitate `source-for-style.md` so the style profile and generation prompt preserve image placement without copying image assets.

Use `--audit-only` when you only need the image inventory and do not want to write placeholder Markdown yet.

Use `scripts/analyze_markdown_style.py` to analyze the example Markdown document.

```bash
python scripts/analyze_markdown_style.py input.md --output style-profile.json
```

The style profile should describe:

- Document size and line count
- Heading levels and heading distribution
- Original heading structure
- Paragraph length habits
- Section length and content distribution
- List, table, blockquote, and code block usage
- Image count, section distribution, and placeholder guidance
- Inferred writing habits
- Generation guidance

Then use `scripts/generate_markdown_prompt.py` to convert the style profile into a writing brief.

```
python scripts/generate_markdown_prompt.py style-profile.json --target-title "Target Document Title" --target-context "Brief target context" --output prompt.md
```

Read `prompt.md` before generating the final Markdown document.

## Target Context Rules

When the target document is about a real school, organization, product, policy, or event:

- Use only facts provided by the user.
- Use placeholders for missing official information.
- Prefer `[待补充：具体信息]` for unknown details.
- Do not fabricate official contact information, report dates, tuition standards, campus addresses, system links, or administrative rules.
- If the user wants factual accuracy, ask them to provide official source material.

## Output Rules

When generating the new document:

1. Provide valid Markdown.
2. Keep the document structure similar to the example.
3. Replace original-specific content with target-specific content.
4. Use placeholders for unknown factual details.
5. Keep heading levels consistent with the style profile.
6. Keep paragraph and list density close to the example.
7. Only include tables if the source document uses tables or the target content clearly benefits from them.
8. If the source document uses images, keep the same number and approximate placement, but output placeholders instead of image links.
9. If the user asks for a file, save the generated Markdown as a `.md` file.

## Quality Check

Before finalizing the document, check:

- The document has a clear title.
- Heading levels do not jump randomly.
- The new document does not copy source-specific content.
- The new document does not include advertising or promotional material from the source.
- Source images are represented by placeholders, not copied URLs or file paths.
- The tone matches the source document.
- Lists, tables, and paragraphs feel similar in density to the example.
- Unknown facts are marked with placeholders.
- The final output is clean Markdown.