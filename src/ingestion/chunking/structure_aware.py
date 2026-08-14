import re
from collections.abc import Callable
from dataclasses import dataclass
from hashlib import sha256

from src.domain.documents import Document, DocumentChunk

_ATX_HEADING_PATTERN = re.compile(
    r"^ {0,3}(#{1,6})[ \t]+(.+?)[ \t]*$"
)

_CLOSING_HASHES_PATTERN = re.compile(
    r"[ \t]+#+[ \t]*$"
)

_TOKEN_PATTERN = re.compile(r"\S+")

TokenCounter = Callable[[str], int]


@dataclass(frozen=True, slots=True)
class _Section:
    content: str
    section_path: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class _Block:
    content: str
    is_code: bool


def count_lexical_tokens(text: str) -> int:
    return len(_TOKEN_PATTERN.findall(text))


def _parse_heading(
    line: str,
) -> tuple[int, str] | None:
    match = _ATX_HEADING_PATTERN.match(
        line.rstrip("\r\n")
    )

    if match is None:
        return None

    heading_marks = match.group(1)
    raw_title = match.group(2)

    title = _CLOSING_HASHES_PATTERN.sub(
        "",
        raw_title,
    ).strip()

    if not title:
        return None

    return len(heading_marks), title


def _parse_fence(
    line: str,
) -> tuple[str, int, str] | None:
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

    return (
        fence_char,
        fence_length,
        remainder,
    )


def _is_closing_fence(
    fence: tuple[str, int, str],
    opening_char: str,
    opening_length: int,
) -> bool:
    fence_char, fence_length, remainder = fence

    return (
        fence_char == opening_char
        and fence_length >= opening_length
        and not remainder.strip()
    )


def _build_section_path(
    headings_by_level: dict[int, str],
) -> tuple[str, ...]:
    return tuple(
        headings_by_level[level]
        for level in sorted(headings_by_level)
    )


def _append_section(
    sections: list[_Section],
    lines: list[str],
    section_path: tuple[str, ...],
) -> None:
    content = "".join(lines)

    if not content.strip():
        return

    sections.append(
        _Section(
            content=content,
            section_path=section_path,
        )
    )


def _split_sections(
    content: str,
) -> list[_Section]:
    sections: list[_Section] = []

    current_lines: list[str] = []
    current_section_path: tuple[str, ...] = ()

    headings_by_level: dict[int, str] = {}

    in_code_block = False
    opening_fence_char: str | None = None
    opening_fence_length = 0

    for line in content.splitlines(keepends=True):
        fence = _parse_fence(line)

        if in_code_block:
            current_lines.append(line)

            if (
                fence is not None
                and opening_fence_char is not None
                and _is_closing_fence(
                    fence,
                    opening_fence_char,
                    opening_fence_length,
                )
            ):
                in_code_block = False
                opening_fence_char = None
                opening_fence_length = 0

            continue

        if fence is not None:
            fence_char, fence_length, _ = fence

            in_code_block = True
            opening_fence_char = fence_char
            opening_fence_length = fence_length

            current_lines.append(line)
            continue

        heading = _parse_heading(line)

        if heading is None:
            current_lines.append(line)
            continue

        _append_section(
            sections,
            current_lines,
            current_section_path,
        )

        heading_level, heading_title = heading

        for level in tuple(headings_by_level):
            if level >= heading_level:
                del headings_by_level[level]

        headings_by_level[heading_level] = heading_title

        current_section_path = _build_section_path(
            headings_by_level
        )

        current_lines = [line]

    _append_section(
        sections,
        current_lines,
        current_section_path,
    )

    return sections


def _split_body_blocks(
    content: str,
) -> list[_Block]:
    blocks: list[_Block] = []
    current_lines: list[str] = []

    in_code_block = False
    opening_fence_char: str | None = None
    opening_fence_length = 0

    for line in content.splitlines(keepends=True):
        fence = _parse_fence(line)

        if in_code_block:
            current_lines.append(line)

            if (
                fence is not None
                and opening_fence_char is not None
                and _is_closing_fence(
                    fence,
                    opening_fence_char,
                    opening_fence_length,
                )
            ):
                blocks.append(
                    _Block(
                        content="".join(current_lines),
                        is_code=True,
                    )
                )

                current_lines = []
                in_code_block = False
                opening_fence_char = None
                opening_fence_length = 0

            continue

        if fence is not None:
            if current_lines:
                blocks.append(
                    _Block(
                        content="".join(current_lines),
                        is_code=False,
                    )
                )
                current_lines = []

            fence_char, fence_length, _ = fence

            in_code_block = True
            opening_fence_char = fence_char
            opening_fence_length = fence_length
            current_lines.append(line)

            continue

        current_lines.append(line)

        if not line.strip():
            blocks.append(
                _Block(
                    content="".join(current_lines),
                    is_code=False,
                )
            )
            current_lines = []

    if current_lines:
        blocks.append(
            _Block(
                content="".join(current_lines),
                is_code=in_code_block,
            )
        )

    return blocks


def _split_plain_text(
    text: str,
    max_tokens: int,
    overlap_tokens: int,
    token_counter: TokenCounter,
) -> list[str]:
    if token_counter(text) <= max_tokens:
        return [text]

    matches = list(_TOKEN_PATTERN.finditer(text))

    if not matches:
        return [text]

    step = max_tokens - overlap_tokens

    parts: list[str] = []
    token_start = 0

    while token_start < len(matches):
        token_end = min(
            token_start + max_tokens,
            len(matches),
        )

        if token_start == 0:
            start = 0
        else:
            start = matches[token_start].start()

        if token_end < len(matches):
            end = matches[token_end].start()
        else:
            end = len(text)

        part = text[start:end]

        if part:
            parts.append(part)

        if token_end == len(matches):
            break

        token_start += step

    return parts


def _extract_heading_prefix(
    content: str,
) -> tuple[str, str]:
    first_line_end = content.find("\n")

    if first_line_end == -1:
        first_line = content
        remainder = ""
    else:
        first_line = content[: first_line_end + 1]
        remainder = content[first_line_end + 1 :]

    if _parse_heading(first_line) is None:
        return "", content

    return first_line, remainder


def _split_section_by_budget(
    section: _Section,
    max_tokens: int,
    overlap_tokens: int,
    token_counter: TokenCounter,
) -> list[str]:
    if token_counter(section.content) <= max_tokens:
        return [section.content]

    heading_prefix, body = _extract_heading_prefix(
        section.content
    )

    heading_tokens = token_counter(heading_prefix)
    body_budget = max_tokens - heading_tokens

    if body_budget <= 0:
        return [section.content]

    effective_overlap_tokens = min(
        overlap_tokens,
        max(body_budget - 1, 0),
    )

    blocks = _split_body_blocks(body)

    chunks: list[str] = []
    plain_parts: list[str] = []

    def flush_plain_parts() -> None:
        if not plain_parts:
            return

        plain_text = "".join(plain_parts)

        split_parts = _split_plain_text(
            plain_text,
            body_budget,
            effective_overlap_tokens,
            token_counter,
        )

        for part in split_parts:
            chunks.append(
                heading_prefix + part
            )

        plain_parts.clear()

    for block in blocks:
        if not block.is_code:
            plain_parts.append(block.content)
            continue

        # Không cho overlap đi xuyên qua code block.
        flush_plain_parts()

        chunks.append(
            heading_prefix + block.content
        )

    flush_plain_parts()

    if not chunks:
        return [section.content]

    return chunks


def build_chunk_id(
    document_id: str,
    chunk_index: int,
) -> str:
    payload = f"{document_id}\n{chunk_index}".encode()
    digest = sha256(payload).hexdigest()

    return f"chunk_{digest}"


class StructureAwareChunker:
    def __init__(
        self,
        max_tokens: int = 350,
        overlap_tokens: int = 0,
        token_counter: TokenCounter = count_lexical_tokens,
    ) -> None:
        if max_tokens <= 0:
            raise ValueError(
                "max_tokens must be greater than zero"
            )

        if overlap_tokens < 0:
            raise ValueError(
                "overlap_tokens must not be negative"
            )

        if overlap_tokens >= max_tokens:
            raise ValueError(
                "overlap_tokens must be smaller than max_tokens"
            )

        self._max_tokens = max_tokens
        self._overlap_tokens = overlap_tokens
        self._token_counter = token_counter

    def chunk(
        self,
        document: Document,
    ) -> list[DocumentChunk]:
        sections = _split_sections(document.content)

        section_chunks: list[
            tuple[str, tuple[str, ...]]
        ] = []

        for section in sections:
            split_contents = _split_section_by_budget(
                section,
                self._max_tokens,
                self._overlap_tokens,
                self._token_counter,
            )

            for content in split_contents:
                section_chunks.append(
                    (
                        content,
                        section.section_path,
                    )
                )

        chunks: list[DocumentChunk] = []

        for chunk_index, (
            content,
            section_path,
        ) in enumerate(section_chunks):
            metadata = dict(document.metadata)

            if document.checksum is not None:
                metadata["document_checksum"] = document.checksum

            title = (
                section_path[-1]
                if section_path
                else document.title
            )

            chunks.append(
                DocumentChunk(
                    chunk_id=build_chunk_id(
                        document.document_id,
                        chunk_index,
                    ),
                    document_id=document.document_id,
                    content=content,
                    dataset=document.dataset,
                    product=document.product,
                    product_version=document.product_version,
                    language=document.language,
                    chunk_index=chunk_index,
                    title=title,
                    source_url=document.source_url,
                    section_path=section_path,
                    metadata=metadata,
                )
            )

        return chunks