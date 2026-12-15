"""The issue forms parse and every required field has a label (task 0237).

GitHub rejects a malformed form silently: the chooser just leaves it out.
"""

from __future__ import annotations

from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parents[2]
FORMS = sorted((ROOT / ".github" / "ISSUE_TEMPLATE").glob("*.yml"))
FORMS = [f for f in FORMS if f.name != "config.yml"]


def test_the_four_forms_are_there():
    assert {f.stem for f in FORMS} == {"bug", "meshing", "feature", "volunteer-run"}


def test_the_volunteer_form_takes_the_file_and_applies_the_label():
    """A volunteer can't label an issue; the form does it (task 0247)."""
    data = yaml.safe_load((ROOT / ".github/ISSUE_TEMPLATE/volunteer-run.yml")
                          .read_text(encoding="utf-8"))
    assert data["labels"] == ["volunteer-run"]
    fields = {b["id"]: b for b in data["body"] if "id" in b}
    assert set(fields) == {"level", "contrib", "check", "wrong"}
    for need in ("level", "contrib", "check"):
        assert fields[need]["validations"]["required"] is True
    assert "drag the file here" in fields["contrib"]["attributes"]["description"].lower()
    assert fields["check"]["attributes"]["render"] == "text"


@pytest.mark.parametrize("form", FORMS, ids=lambda f: f.stem)
def test_a_form_has_name_description_and_labelled_body(form):
    data = yaml.safe_load(form.read_text(encoding="utf-8"))
    assert data["name"] and data["description"] and data["body"]
    ids = [b["id"] for b in data["body"] if "id" in b]
    assert len(ids) == len(set(ids)), "ids repeat"
    for block in data["body"]:
        assert block["type"] in {"markdown", "textarea", "input", "dropdown", "checkboxes"}
        if block["type"] == "markdown":
            assert block["attributes"]["value"].strip()
            continue
        assert block["attributes"].get("label"), block
    assert any(b.get("validations", {}).get("required") for b in data["body"])


def test_the_chooser_offers_no_blank_issue_and_its_links():
    data = yaml.safe_load((ROOT / ".github" / "ISSUE_TEMPLATE" / "config.yml").read_text(encoding="utf-8"))
    assert data["blank_issues_enabled"] is False
    urls = " ".join(link["url"] for link in data["contact_links"])
    assert "discussions" in urls and "GUIDE.md" in urls and "VOLUNTEERS.md" in urls
    for link in data["contact_links"]:
        assert link["name"] and link["about"]


def test_contributing_links_the_code_of_conduct():
    assert (ROOT / "CODE_OF_CONDUCT.md").is_file()
    assert "CODE_OF_CONDUCT.md" in (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
