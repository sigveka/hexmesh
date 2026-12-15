"""
The try-it notebook (task 0239): ``docs/notebooks/try-hexmesh.ipynb`` opens
in Colab from a badge and meshes the README's insulated tee.  These tests
run its code with the repository's hexmesh (the install cell left out), so
it keeps in step with the API, and check it is stored clean and linked.
"""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
NOTEBOOK = ROOT / "docs" / "notebooks" / "try-hexmesh.ipynb"
COLAB = ("https://colab.research.google.com/github/sigveka/hexmesh/blob/main/"
         "docs/notebooks/try-hexmesh.ipynb")


def notebook() -> dict:
    return json.loads(NOTEBOOK.read_text(encoding="utf-8"))


def code_cells() -> list[str]:
    return ["".join(c["source"]) for c in notebook()["cells"] if c["cell_type"] == "code"]


def test_the_notebook_is_stored_without_outputs():
    """So it diffs cleanly; Colab runs it fresh."""
    nb = notebook()
    assert nb["nbformat"] == 4
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            assert c["outputs"] == [] and c["execution_count"] is None


def test_five_steps_install_first():
    """Five steps, a sentence each; the fifth, *Next*, is links."""
    steps = re.findall(r"^\*\*(\d)\. ", "".join(
        "".join(c["source"]) + "\n" for c in notebook()["cells"] if c["cell_type"] == "markdown"),
        re.M)
    assert steps == ["1", "2", "3", "4", "5"]
    cells = code_cells()
    assert len(cells) == 4
    assert cells[0].startswith("%pip install") and all("%pip" not in c for c in cells[1:])
    assert "openfoam" not in "".join(cells).lower().replace("write_openfoam", "")


def test_it_installs_the_release_the_readme_installs():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    wheel = re.search(r"pip install (https://\S+\.whl)", readme).group(1)
    assert f"%pip install -q {wheel}\n" in code_cells()[0]
    version = re.search(r"/v([\d.]+)/", wheel).group(1)
    steps = [("".join(c["source"])) for c in notebook()["cells"] if c["cell_type"] == "markdown"]
    assert f"hexmesh {version} brings gmsh" in steps[1]


@pytest.mark.parametrize("page, badge", [("README.md", "docs/badges/colab.svg"),
                                         ("docs/guide/install.md", "../badges/colab.svg"),
                                         ("docs/GUIDE.md", "badges/colab.svg")])
def test_the_badge_opens_it_in_colab(page, badge):
    text = (ROOT / page).read_text(encoding="utf-8")
    assert f"[![Open in Colab]({badge})]({COLAB})" in text
    assert (ROOT / page).parent.joinpath(badge).resolve().is_file()   # a local picture
    assert COLAB.endswith(NOTEBOOK.relative_to(ROOT).as_posix())


def test_the_code_runs_with_the_repository_s_hexmesh(monkeypatch, tmp_path):
    """Every cell but the install, as Run all would: the two counts agree
    and the picture has its two panels."""
    pytest.importorskip("matplotlib")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    monkeypatch.chdir(tmp_path)
    ns: dict = {}
    try:
        for src in code_cells()[1:]:
            exec(compile(src, str(NOTEBOOK), "exec"), ns)
        assert ns["mesh"].cell_count == ns["asm"].cell_count() > 10_000
        assert len(plt.gcf().axes) == 2
    finally:
        plt.close("all")
        if "mesh" in ns:
            ns["mesh"].close()
