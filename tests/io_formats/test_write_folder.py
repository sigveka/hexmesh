#        _.-------._
#    .-''     |     ''-.
#  .'  \      |      /  '.     _                                         _
# /     +-----+-----+     \   | |__   ___  __  __  _ __ ___   ___  ___  | |__
# |     |     |     |     |   | '_ \ / _ \ \ \/ / | '_ ` _ \ / _ \/ __| | '_ \
# |-----+-----+-----+-----|   | | | |  __/  >  <  | | | | | |  __/\__ \ | | | |
# |     |     |     |     |   |_| |_|\___| /_/\_\ |_| |_| |_|\___||___/ |_| |_|
# \     +-----+-----+     /
#  '.  /      |      \  .'    structured all-hex meshes for pipe networks
#    '-..     |     ..-'
#        '---------'
#
"""
Writing into a folder that doesn't exist (task 0233): ``write`` and
``write_openfoam`` raise one coded ``AssemblyError`` naming the folder,
before any meshing, inside a ``Session`` or outside one, and leave
nothing behind (``write_openfoam``'s roles file included).
"""

import os

import pytest

from hexmesh import Assembly, PipeSpec, Session, Straight
from hexmesh.assembly import AssemblyError
from hexmesh.errors import CODES


def _pipe():
    asm = Assembly(PipeSpec(n_arc=2).core("fluid", radius=0.1, n_radial=2),
                   direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Straight(0.3, n_layers=2))
    return asm


def test_the_code_is_registered():
    assert "write_folder_missing" in CODES


@pytest.mark.parametrize("in_session", [True, False], ids=["session", "no-session"])
@pytest.mark.parametrize("writer", ["write", "write_openfoam"])
def test_a_missing_folder_is_one_coded_error_naming_it(tmp_path, writer, in_session):
    missing = tmp_path / "foam"
    path = missing / "pipe.msh"

    def call():
        asm = _pipe()
        with pytest.raises(AssemblyError, match="does not exist") as e:
            getattr(asm, writer)(str(path))
        return asm, e.value

    if in_session:
        with Session("folder"):
            asm, err = call()
    else:
        asm, err = call()
    assert err.code == "write_folder_missing"
    assert str(missing) in str(err)
    assert err.value == str(missing)
    assert not missing.exists() and list(tmp_path.iterdir()) == []


def test_the_message_names_the_folder_as_written(tmp_path):
    """The path appears as the user wrote it, not as a repr: a repr doubles
    Windows' backslashes (CI on Windows, 2026-12-14).  A backslash and a
    quote in a POSIX folder name show the same here."""
    missing = tmp_path / ("it's" + ("\\x" if os.sep == "/" else ""))
    with pytest.raises(AssemblyError) as e:
        _pipe().write(str(missing / "pipe.msh"))
    assert f"'{missing}'" in str(e.value)


def test_a_mesh_writes_into_a_missing_folder_with_the_same_error(tmp_path):
    with _pipe().to_mesh() as m, pytest.raises(AssemblyError) as e:
        m.write(str(tmp_path / "out" / "pipe.vtk"))
    assert e.value.code == "write_folder_missing"


def test_an_existing_folder_still_writes(tmp_path):
    (tmp_path / "foam").mkdir()
    _pipe().write(str(tmp_path / "foam" / "pipe.msh"))
    assert (tmp_path / "foam" / "pipe.msh").stat().st_size > 0
