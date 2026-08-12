import ast
from pathlib import Path

BUSINESS_ROOTS = (
    Path("src/domain"),
    Path("src/services"),
)

FORBIDDEN_IMPORT_ROOTS = {
    "chromadb",
    "langfuse",
    "litellm",
    "minio",
    "redis",
    "sqlalchemy",
}


def _collect_import_roots(path: Path) -> set[str]:
    tree = ast.parse(
        path.read_text(encoding="utf-8"),
        filename=str(path),
    )

    imported_roots: set[str] = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported_roots.add(alias.name.split(".", maxsplit=1)[0])

        if isinstance(node, ast.ImportFrom) and node.module is not None:
            imported_roots.add(node.module.split(".", maxsplit=1)[0])

    return imported_roots


def test_business_layer_does_not_import_infrastructure_sdks() -> None:
    violations: list[str] = []

    for root in BUSINESS_ROOTS:
        for path in sorted(root.rglob("*.py")):
            imported_roots = _collect_import_roots(path)

            forbidden_imports = (
                imported_roots & FORBIDDEN_IMPORT_ROOTS
            )

            for imported_module in sorted(forbidden_imports):
                violations.append(
                    f"{path}: imports {imported_module}"
                )

    assert not violations, (
        "Business layer must depend on ports instead of "
        "infrastructure SDKs:\n"
        + "\n".join(violations)
    )