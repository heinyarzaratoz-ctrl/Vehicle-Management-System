import ast
from pathlib import Path


VERSIONS_DIR = Path(__file__).resolve().parents[1] / "alembic" / "versions"
MAX_ALEMBIC_VERSION_LENGTH = 32


def _revision_values() -> dict[str, str | None]:
    revisions: dict[str, str | None] = {}
    for path in VERSIONS_DIR.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        revision = None
        down_revision = None
        for node in tree.body:
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id == "revision":
                        revision = ast.literal_eval(node.value)
                    if isinstance(target, ast.Name) and target.id == "down_revision":
                        down_revision = ast.literal_eval(node.value)
        if revision:
            revisions[revision] = down_revision
    return revisions


def test_alembic_revision_ids_fit_default_version_table():
    revisions = _revision_values()

    assert revisions
    assert all(len(revision) <= MAX_ALEMBIC_VERSION_LENGTH for revision in revisions)


def test_alembic_migrations_form_single_linear_chain():
    revisions = _revision_values()
    down_revisions = {down_revision for down_revision in revisions.values() if down_revision}
    heads = set(revisions) - down_revisions
    roots = [revision for revision, down_revision in revisions.items() if down_revision is None]

    assert len(roots) == 1
    assert len(heads) == 1
    assert all(down_revision in revisions for down_revision in down_revisions)


def test_migrations_include_current_schema_expansions():
    migration_source = "\n".join(
        path.read_text(encoding="utf-8") for path in VERSIONS_DIR.glob("*.py")
    )

    assert "employee_id" in migration_source
    assert "requestor" in migration_source
    assert "actual_arrival_order" in migration_source
    assert "assigned_task_id" in migration_source
