import pytest

from dev_team_agents.tools import sandbox_tools as st

list_files = st.list_files.func
read_file = st.read_file.func
write_file = st.write_file.func
edit_file = st.edit_file.func


@pytest.mark.parametrize("path", ["../escape.txt", "/etc/passwd", "backend/../../escape.txt", "~/x.txt/../../.."])
def test_paths_outside_the_sandbox_are_refused(sandbox, path):
    assert "outside the sandbox" in write_file(path, "x")
    assert "outside the sandbox" in read_file(path) or "No such file" in read_file(path)
    assert not (sandbox.parent / "escape.txt").exists()


def test_symlink_out_of_the_sandbox_is_refused(sandbox, tmp_path):
    (tmp_path / "secret.txt").write_text("secret")
    (sandbox / "link").symlink_to(tmp_path)
    assert "outside the sandbox" in read_file("link/secret.txt")


def test_write_creates_folders_and_read_returns_content(sandbox):
    assert "Wrote 5 characters" in write_file("backend/app/main.py", "hello")
    assert (sandbox / "backend/app/main.py").read_text() == "hello"
    assert read_file("backend/app/main.py") == "hello"


def test_read_missing_and_binary_files(sandbox):
    assert "No such file" in read_file("nope.txt")
    (sandbox / "img.bin").write_bytes(b"\xff\xfe\x00\x81")
    assert "not a text file" in read_file("img.bin")


def test_read_trims_huge_files(sandbox):
    write_file("big.txt", "a" * (st.MAX_READ_CHARS + 5000))
    result = read_file("big.txt")
    assert "characters omitted" in result
    assert len(result) < st.MAX_READ_CHARS + 100


def test_edit_requires_exactly_one_match(sandbox):
    write_file("f.txt", "one two two")
    assert "not found" in edit_file("f.txt", "three", "x")
    assert "appears 2 times" in edit_file("f.txt", "two", "x")
    assert (sandbox / "f.txt").read_text() == "one two two"
    assert edit_file("f.txt", "one", "1") == "Edited f.txt."
    assert (sandbox / "f.txt").read_text() == "1 two two"


def test_edit_missing_file(sandbox):
    assert "No such file" in edit_file("nope.txt", "a", "b")


def test_list_skips_dependency_folders(sandbox):
    write_file("frontend/src/App.tsx", "x")
    write_file("frontend/node_modules/react/index.js", "x")
    write_file("backend/.venv/lib/site.py", "x")
    listing = list_files().splitlines()
    assert "frontend/src/App.tsx" in listing
    assert "frontend/src/" in listing
    assert not any("node_modules" in line or ".venv" in line for line in listing)


def test_list_subfolder_missing_and_empty(sandbox):
    write_file("backend/main.py", "x")
    assert list_files("backend") == "backend/main.py"
    assert "No such folder" in list_files("nope")
    (sandbox / "empty").mkdir()
    assert "is empty" in list_files("empty")


def test_list_caps_entries(sandbox):
    for i in range(st.MAX_LIST_ENTRIES + 10):
        (sandbox / f"f{i:04}.txt").write_text("")
    result = list_files()
    assert f"more than {st.MAX_LIST_ENTRIES} entries" in result
    assert len(result.splitlines()) == st.MAX_LIST_ENTRIES + 1


def test_trim_keeps_head_and_tail():
    text = "H" * 100 + "M" * 1000 + "T" * 100
    result = st._trim(text, 300)
    assert result.startswith("H" * 100) and result.endswith("T" * 100)
    assert "characters omitted" in result


def test_tools_are_never_cached():
    for t in st.sandbox_tools:
        assert t.cache_function("anything", "result") is False
