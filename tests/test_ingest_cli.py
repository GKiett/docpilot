import json
from pathlib import Path

from scripts.ingest import main


def test_ingest_cli_creates_processed_artifacts(
    tmp_path: Path,
) -> None:
    source_dir = tmp_path / "raw"
    output_dir = tmp_path / "processed"

    source_dir.mkdir()

    (source_dir / "guide.md").write_text(
        "# FastAPI\n\nDependency injection.\n",
        encoding="utf-8",
    )

    (source_dir / "notes.txt").write_text(
        "Docker container basics.\n",
        encoding="utf-8",
    )

    exit_code = main(
        [
            "--source",
            str(source_dir),
            "--output",
            str(output_dir),
            "--dataset",
            "technical-docs",
            "--product",
            "fastapi",
            "--product-version",
            "v1",
            "--language",
            "en",
        ]
    )

    assert exit_code == 0

    assert (
        output_dir / "documents.jsonl"
    ).is_file()

    assert (
        output_dir / "chunks.jsonl"
    ).is_file()

    assert (
        output_dir / "manifest.json"
    ).is_file()


def test_ingest_cli_manifest_contains_expected_counts(
    tmp_path: Path,
) -> None:
    source_dir = tmp_path / "raw"
    output_dir = tmp_path / "processed"

    source_dir.mkdir()

    (source_dir / "guide.md").write_text(
        "# FastAPI\n\nDependencies.\n",
        encoding="utf-8",
    )

    (source_dir / "empty.txt").write_text(
        "   \n\n",
        encoding="utf-8",
    )

    exit_code = main(
        [
            "--source",
            str(source_dir),
            "--output",
            str(output_dir),
            "--dataset",
            "technical-docs",
            "--product",
            "fastapi",
            "--product-version",
            "v1",
            "--language",
            "en",
        ]
    )

    assert exit_code == 0

    manifest = json.loads(
        (
            output_dir / "manifest.json"
        ).read_text(
            encoding="utf-8"
        )
    )

    assert manifest["counts"]["documents"] == 1
    assert manifest["counts"]["chunks"] == 1
    assert manifest["counts"]["skipped"] == 1


def test_ingest_cli_rerun_is_deterministic(
    tmp_path: Path,
) -> None:
    source_dir = tmp_path / "raw"
    output_dir = tmp_path / "processed"

    source_dir.mkdir()

    (source_dir / "guide.md").write_text(
        (
            "# Dependencies\n\n"
            "one two three four five six seven eight "
            "nine ten eleven twelve\n"
        ),
        encoding="utf-8",
    )

    arguments = [
        "--source",
        str(source_dir),
        "--output",
        str(output_dir),
        "--dataset",
        "technical-docs",
        "--product",
        "fastapi",
        "--product-version",
        "v1",
        "--language",
        "en",
        "--max-tokens",
        "6",
        "--overlap-tokens",
        "2",
    ]

    first_exit_code = main(arguments)

    first_documents = (
        output_dir / "documents.jsonl"
    ).read_bytes()

    first_chunks = (
        output_dir / "chunks.jsonl"
    ).read_bytes()

    first_manifest = (
        output_dir / "manifest.json"
    ).read_bytes()

    second_exit_code = main(arguments)

    assert first_exit_code == 0
    assert second_exit_code == 0

    assert (
        output_dir / "documents.jsonl"
    ).read_bytes() == first_documents

    assert (
        output_dir / "chunks.jsonl"
    ).read_bytes() == first_chunks

    assert (
        output_dir / "manifest.json"
    ).read_bytes() == first_manifest


def test_ingest_cli_returns_one_for_missing_source(
    tmp_path: Path,
) -> None:
    exit_code = main(
        [
            "--source",
            str(tmp_path / "missing"),
            "--output",
            str(tmp_path / "processed"),
            "--dataset",
            "technical-docs",
            "--product",
            "fastapi",
            "--product-version",
            "v1",
            "--language",
            "en",
        ]
    )

    assert exit_code == 1


def test_ingest_cli_returns_one_for_invalid_chunk_config(
    tmp_path: Path,
) -> None:
    source_dir = tmp_path / "raw"
    source_dir.mkdir()

    exit_code = main(
        [
            "--source",
            str(source_dir),
            "--output",
            str(tmp_path / "processed"),
            "--dataset",
            "technical-docs",
            "--product",
            "fastapi",
            "--product-version",
            "v1",
            "--language",
            "en",
            "--max-tokens",
            "10",
            "--overlap-tokens",
            "10",
        ]
    )

    assert exit_code == 1