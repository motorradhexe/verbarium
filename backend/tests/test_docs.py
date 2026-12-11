"""The user guide's workflow table matches the workflow rules.

The documentation describes the workflow in prose and in a table per
language. The table is what readers rely on, so it is checked against
`TRANSITIONS`: a change to the rules without a change to the docs fails here.
"""

from pathlib import Path

import pytest

from app.models.enums import Role, TermStatus
from app.services.workflow import TRANSITIONS, Action

DOCS = Path(__file__).resolve().parents[2] / "docs"

LABELS = {
    "en": {
        "file": "user/workflow.md",
        "header": "| Step |",
        "actions": {
            "Submit for review": Action.SUBMIT,
            "Start review": Action.START_REVIEW,
            "Request changes": Action.REQUEST_CHANGES,
            "Approve": Action.APPROVE,
            "Reject": Action.REJECT,
        },
        "statuses": {
            "Draft": TermStatus.DRAFT,
            "Proposed": TermStatus.PROPOSED,
            "In review": TermStatus.IN_REVIEW,
            "Approved": TermStatus.APPROVED,
            "Rejected": TermStatus.REJECTED,
        },
        "roles": {
            "Viewer": Role.VIEWER,
            "Contributor": Role.CONTRIBUTOR,
            "Editor": Role.EDITOR,
            "Reviewer": Role.REVIEWER,
            "Approver": Role.APPROVER,
            "Admin": Role.ADMIN,
        },
        "yes": "Yes",
        "no": "No",
    },
    "de": {
        "file": "user/workflow.md",
        "header": "| Schritt |",
        "actions": {
            "Zur Prüfung einreichen": Action.SUBMIT,
            "Prüfung beginnen": Action.START_REVIEW,
            "Überarbeitung erbitten": Action.REQUEST_CHANGES,
            "Freigeben": Action.APPROVE,
            "Ablehnen": Action.REJECT,
        },
        "statuses": {
            "Entwurf": TermStatus.DRAFT,
            "Vorgeschlagen": TermStatus.PROPOSED,
            "In Prüfung": TermStatus.IN_REVIEW,
            "Freigegeben": TermStatus.APPROVED,
            "Abgelehnt": TermStatus.REJECTED,
        },
        "roles": {
            "Leser": Role.VIEWER,
            "Einreicher": Role.CONTRIBUTOR,
            "Bearbeiter": Role.EDITOR,
            "Prüfer": Role.REVIEWER,
            "Freigeber": Role.APPROVER,
            "Administrator": Role.ADMIN,
        },
        "yes": "Ja",
        "no": "Nein",
    },
}


def workflow_rows(language: str) -> list[list[str]]:
    labels = LABELS[language]
    path = DOCS / language / labels["file"]
    if not path.exists():
        pytest.skip(f"{path} is not part of this checkout")
    lines = path.read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith(labels["header"]))
    rows = []
    for line in lines[start + 2 :]:  # skip header and separator
        if not line.startswith("|"):
            break
        rows.append([cell.strip() for cell in line.strip("|").split("|")])
    return rows


@pytest.mark.parametrize("language", sorted(LABELS))
def test_workflow_table_matches_the_transitions(language: str) -> None:
    labels = LABELS[language]
    documented = {}
    for step, sources, target, role, reason in workflow_rows(language):
        action = labels["actions"][step]
        documented[action] = (
            frozenset(labels["statuses"][name.strip()] for name in sources.split(",")),
            labels["statuses"][target],
            labels["roles"][role],
            {labels["yes"]: True, labels["no"]: False}[reason],
        )

    actual = {
        action: (t.from_statuses, t.to_status, t.minimum_role, t.requires_comment)
        for action, t in TRANSITIONS.items()
    }
    assert documented == actual
