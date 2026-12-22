"""CSV import and export. → D10, D11"""

import csv
import io

import pytest
from fastapi.testclient import TestClient

from app.models.enums import Role
from app.services.csv_format import guess_target
from tests.conftest import patch_term


def run(client: TestClient, content: str, **options) -> dict:
    response = client.post("/api/import/csv", json={"content": content, **options})
    assert response.status_code == 200, response.text
    return response.json()


def do(client: TestClient, content: str, **options) -> dict:
    return run(client, content, dry_run=False, **options)


def export(client: TestClient, **params) -> list[dict]:
    response = client.get("/api/export/csv", params=params)
    assert response.status_code == 200, response.text
    text = response.content.decode("utf-8-sig")
    delimiter = ";" if params.get("delimiter") == "semicolon" else ","
    return list(csv.DictReader(io.StringIO(text, newline=""), delimiter=delimiter))


def concepts(client: TestClient) -> list[dict]:
    items = client.get("/api/concepts").json()["items"]
    return [client.get(f"/api/concepts/{item['id']}").json() for item in items]


SIMPLE = (
    "Deutsch;Englisch;Definition DE;Synonyme (de);Sachgebiet\n"
    "Mahlgrad;grind size;Wie fein, wie grob.;Mahlfeinheit | Feinheit;Zubereitung\n"
    "Crema;;;;\n"
)


class TestImport:
    def test_a_spreadsheet_is_understood_from_its_headers(self, client, as_role, languages):
        as_role(Role.EDITOR)

        preview = run(client, SIMPLE)

        assert [column["target"] for column in preview["columns"]] == [
            "term.de", "term.en", "definition.de", "admitted.de", "domains",
        ]  # fmt: skip
        assert (preview["concepts"], preview["entries"]) == (2, 3)
        assert preview["new_domains"] == ["Zubereitung"]
        assert preview["imported"] is False
        assert concepts(client) == []

    def test_it_creates_what_the_preview_announced(self, client, as_role, languages):
        as_role(Role.EDITOR)

        assert do(client, SIMPLE)["imported"] is True

        found = {concept["term_entries"][0]["term"]: concept for concept in concepts(client)}
        grind = found["Mahlgrad"]
        german = next(e for e in grind["term_entries"] if e["language_code"] == "de")
        assert german["origin"] == "import"
        assert german["status"] == "proposed"
        assert german["definition"] == "Wie fein, wie grob."
        assert [(d["text"], d["usage_status"]) for d in german["designations"]] == [
            ("Mahlgrad", "preferred"),
            ("Mahlfeinheit", "admitted"),
            ("Feinheit", "admitted"),
        ]
        assert [domain["name"] for domain in grind["domains"]] == ["Zubereitung"]

    def test_rows_with_a_common_concept_form_one(self, client, as_role, languages):
        as_role(Role.EDITOR)
        do(
            client,
            "concept,language,term,usage_status,gender,usage_note,definition\n"
            "1,de,Mahlgrad,bevorzugt,m,,Wie fein.\n"
            "1,de,Malgrad,verboten,,Schreibfehler,\n"
            "1,en,grind size,,,,\n"
            "2,de,Crema,preferred,f,,\n",
        )

        by_size = sorted(concepts(client), key=lambda concept: len(concept["term_entries"]))
        assert [len(concept["term_entries"]) for concept in by_size] == [1, 2]
        german = next(e for e in by_size[1]["term_entries"] if e["language_code"] == "de")
        forbidden = german["designations"][1]
        assert (forbidden["usage_status"], forbidden["usage_note"]) == (
            "forbidden", "Schreibfehler",
        )  # fmt: skip
        assert german["designations"][0]["gender"] == "masculine"

    def test_the_mapping_can_be_given(self, client, as_role, languages):
        as_role(Role.EDITOR)
        content = "A\tB\tC\nCrema\tSchaum\tx\n"

        assert run(client, content)["problem"] == "no_term_column"
        assert run(client, content, mapping=["term", "definition", None])["problem"] == (
            "no_language"
        )
        do(client, content, mapping=["term", "definition", None], default_language="de")

        assert concepts(client)[0]["term_entries"][0]["definition"] == "Schaum"

    @pytest.mark.parametrize(
        "mapping", [["term.de"], ["term.fr", None, None], ["price", None, None]]
    )
    def test_a_mapping_that_does_not_fit_is_refused(self, client, as_role, languages, mapping):
        as_role(Role.EDITOR)
        response = client.post(
            "/api/import/csv", json={"content": "A,B,C\n1,2,3\n", "mapping": mapping}
        )
        assert response.status_code == 422

    @pytest.mark.parametrize(
        ("line", "code", "value"),
        [
            ("1,fr,Café,,,", "unknown_language", "fr"),
            ("1,,Café,,,", "missing_language", ""),
            ("1,de,Café,maybe,,", "invalid_value", "maybe"),
            ("1,de,Café,forbidden,,", "missing_preferred", "Café"),
            ("1,de,,,,Nur eine Definition", "missing_term", "Nur eine Definition"),
            ("1,de,Café,,Café,", "duplicate_designation", "Café"),
            ("1,de,Eins,,,\n1,de,Zwei,,,", "several_preferred", "Zwei"),
            ("1,de,Eins,,,A\n1,de,Zwei,admitted,,B", "conflicting_value", "B"),
        ],
    )
    def test_errors_name_the_row(self, client, as_role, languages, line, code, value):
        as_role(Role.EDITOR)
        content = (
            "concept,language,term,usage_status,admitted,definition\n"
            f"0,de,Gut,,,\n\n{line}\n"
        )

        preview = run(client, content)

        error = preview["errors"][0]
        assert (error["code"], error["value"]) == (code, value)
        # Row 3 is blank and still counts, as it does in a spreadsheet.
        assert error["row"] in (4, 5)
        assert preview["concepts"] == 1

    def test_errors_stop_the_import_unless_skipped(self, client, as_role, languages):
        as_role(Role.EDITOR)
        content = "language,term\nde,Gut\nfr,Café\n"

        refused = client.post("/api/import/csv", json={"content": content, "dry_run": False})
        assert refused.status_code == 422
        assert concepts(client) == []

        do(client, content, skip_invalid=True)
        assert len(concepts(client)) == 1

    def test_existing_terms_are_not_added_twice(self, client, as_role, languages):
        as_role(Role.EDITOR)
        do(client, SIMPLE)

        again = do(client, SIMPLE)

        assert (again["concepts"], again["duplicate_count"]) == (0, 2)
        assert again["duplicates"][0]["concept_id"] is not None
        assert len(concepts(client)) == 2
        # Homonyms are real, so it can be asked for.
        assert do(client, SIMPLE, skip_duplicates=False)["concepts"] == 2

    def test_a_term_twice_in_the_file_is_added_once(self, client, as_role, languages):
        as_role(Role.EDITOR)
        result = do(client, "term.de\nCrema\ncrema\n")
        assert (result["concepts"], result["duplicate_count"]) == (1, 1)
        assert result["duplicates"][0]["concept_id"] is None


class TestTargetStatus:
    def test_adopting_as_approved_takes_an_approver(self, client, as_role, languages):
        as_role(Role.REVIEWER)
        response = client.post(
            "/api/import/csv", json={"content": SIMPLE, "target_status": "approved"}
        )
        assert response.status_code == 403

    def test_without_a_definition_an_entry_is_queued_instead(self, client, as_role, languages):
        """An import is no way around what approval requires. → D5"""
        as_role(Role.APPROVER)

        result = do(client, SIMPLE, target_status="approved")

        assert result["held_back"] == 2
        statuses = {
            entry["term"]: entry["status"]
            for concept in concepts(client)
            for entry in concept["term_entries"]
        }
        assert statuses == {
            "Mahlgrad": "approved", "grind size": "proposed", "Crema": "proposed",
        }  # fmt: skip

    def test_the_history_shows_the_status_it_was_given(self, client, as_role, languages):
        as_role(Role.EDITOR)
        do(client, "term.de\nCrema\n")
        entry = concepts(client)[0]["term_entries"][0]
        changes = client.get(f"/api/terms/{entry['id']}/history").json()
        assert {change["field"] for change in changes} == {"created", "status"}

    def test_a_contributor_may_not_import(self, client, as_role, languages):
        as_role(Role.CONTRIBUTOR)
        assert client.post("/api/import/csv", json={"content": SIMPLE}).status_code == 403


FULL = (
    "concept,domains,language,term,usage_status,usage_note,term_type,part_of_speech,gender,"
    "number,designation_source,definition,context_example,source,notes\n"
    '1,A | B,de,"Mühle, elektrisch",preferred,,full_form,noun,feminine,singular,DIN,'
    '"Mahlt; ""fein""\nund grob.",Die Mühle mahlt.,Handbuch,Intern\n'
    "1,A | B,de,=Muehle,forbidden,Schreibweise,,,,,,,,,\n"
    "1,A | B,en,grinder,preferred,,,,,,,Grinds.,,,\n"
)


class TestExport:
    @pytest.fixture
    def filled(self, client, as_role, languages):
        as_role(Role.APPROVER)
        do(client, FULL, target_status="approved")
        do(client, "term.de,definition.de\nCrema,\n", target_status="approved")

    def test_only_approved_entries_leave(self, client, as_role, filled):
        as_role(Role.VIEWER)
        assert [row["term.de"] for row in export(client)] == ["Mühle, elektrisch"]
        assert [row["term.de"] for row in export(client, status="proposed")] == [
            "Mühle, elektrisch"
        ]

    def test_an_unapproved_language_is_left_blank(self, client, as_role, filled):
        concept = next(c for c in concepts(client) if len(c["term_entries"]) == 2)
        english = next(e for e in concept["term_entries"] if e["language_code"] == "en")
        patch_term(client, english["id"], definition="Changed.")

        row = export(client)[0]

        assert (row["term.de"], row["term.en"]) == ("Mühle, elektrisch", "")
        rows = export(client, layout="designations")
        assert {row["language"] for row in rows} == {"de"}

    def test_the_filters_of_the_list_apply(self, client, filled):
        assert export(client, query="Mühlen") != []
        assert export(client, query="Tasse") == []

    def test_a_retired_concept_has_to_be_asked_for(self, client, filled):
        for concept in concepts(client):
            client.post(f"/api/concepts/{concept['id']}/deprecate", json={})
        assert export(client) == []
        assert len(export(client, lifecycle="deprecated")) == 1

    def test_notes_stay_with_the_editors(self, client, as_role, filled):
        assert export(client)[0]["notes.de"] == "Intern"
        as_role(Role.CONTRIBUTOR)
        for layout in ("concepts", "designations"):
            assert not [name for name in export(client, layout=layout)[0] if "notes" in name]

    def test_a_cell_never_starts_a_formula(self, client, filled):
        assert export(client)[0]["forbidden.de"] == "'=Muehle"

    @pytest.mark.parametrize("delimiter", ["comma", "semicolon"])
    def test_what_was_exported_can_be_imported_unchanged(self, client, as_role, filled, delimiter):
        params = {"layout": "designations", "delimiter": delimiter}
        volatile = ("concept", "updated_at")

        def content() -> list[dict]:
            return [
                {key: value for key, value in row.items() if key not in volatile}
                for row in export(client, **params)
            ]

        before = content()
        file = client.get("/api/export/csv", params=params).content.decode("utf-8")
        as_role(Role.ADMIN)
        for concept in concepts(client):
            client.delete(f"/api/concepts/{concept['id']}")
        assert export(client) == []

        do(client, file, target_status="approved")

        assert content() == before
        assert before[0]["definition"] == 'Mahlt; "fein"\nund grob.'

    def test_the_spreadsheet_layout_comes_back_too(self, client, as_role, filled):
        file = client.get("/api/export/csv").content.decode("utf-8")
        preview = run(client, file, skip_duplicates=False)
        assert (preview["error_count"], preview["concepts"], preview["entries"]) == (0, 1, 2)


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        ("Term", "term"), ("DE", "term.de"), ("Benennung (EN)", "term.en"),
        ("definition.de", "definition.de"), ("Englisch", "term.en"),
        ("Verboten DE", "forbidden.de"), ("Preis", "None"), ("Code", "None"),
        ("Sprache DE", "None"),
    ],
)  # fmt: skip
def test_headers(header: str, expected: str) -> None:
    assert str(guess_target(header, {"de": "German", "en": "English"})) == expected


@pytest.mark.parametrize(
    ("content", "problem"), [("", "empty"), ("term.de\n", "empty"), ("term.de\n\0\n", "any")]
)
def test_a_useless_file_is_no_crash(client, as_role, languages, content, problem) -> None:
    as_role(Role.EDITOR)
    result = run(client, content)
    assert problem == "any" or result["problem"] == problem


def test_the_same_language_in_two_spellings_is_refused(client, as_role, languages) -> None:
    as_role(Role.EDITOR)
    entries = [
        {"language_code": code, "designations": [{"text": "x", "usage_status": "preferred"}]}
        for code in ("de", "DE")
    ]
    assert client.post("/api/concepts", json={"terms": entries}).status_code == 422
