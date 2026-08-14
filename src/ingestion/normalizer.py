from dataclasses import replace

from src.domain.documents import Document


def _parse_fence(line: str) -> tuple[str, int, str] | None:
    stripped = line.lstrip()

    if not stripped:
        return None

    fence_char = stripped[0]

    if fence_char not in {"`", "~"}:
        return None

    fence_length = 0

    for character in stripped:
        if character != fence_char:
            break

        fence_length += 1

    if fence_length < 3:
        return None

    remainder = stripped[fence_length:]

    return fence_char, fence_length, remainder


def normalize_text(content: str) -> str:
    normalized = (
        content.replace("\r\n", "\n")
        .replace("\r", "\n")
        .removeprefix("\ufeff")
    )

    lines = normalized.split("\n")

    normalized_lines: list[str] = []

    in_code_block = False
    opening_fence_char: str | None = None
    opening_fence_length = 0
    previous_line_was_blank = False

    for line in lines:
        fence = _parse_fence(line)

        if not in_code_block and fence is not None:
            fence_char, fence_length, _ = fence

            in_code_block = True
            opening_fence_char = fence_char
            opening_fence_length = fence_length

            normalized_lines.append(line)
            previous_line_was_blank = False

            continue

        if in_code_block:
            normalized_lines.append(line)

            if fence is not None:
                fence_char, fence_length, remainder = fence

                is_closing_fence = (
                    fence_char == opening_fence_char
                    and fence_length >= opening_fence_length
                    and not remainder.strip()
                )

                if is_closing_fence:
                    in_code_block = False
                    opening_fence_char = None
                    opening_fence_length = 0

            continue

        if not line.strip():
            if not previous_line_was_blank:
                normalized_lines.append("")

            previous_line_was_blank = True
            continue

        normalized_lines.append(line)
        previous_line_was_blank = False

    while normalized_lines and normalized_lines[0] == "":
        normalized_lines.pop(0)

    while normalized_lines and normalized_lines[-1] == "":
        normalized_lines.pop()

    normalized_content = "\n".join(normalized_lines)

    if normalized_content:
        normalized_content += "\n"

    return normalized_content


def normalize_document(document: Document) -> Document:
    return replace(
        document,
        content=normalize_text(document.content),
    )