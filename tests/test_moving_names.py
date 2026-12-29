"""NO TEST DEMANDS A WHOLE NAME LIST FROM THE COMMITTED SNAPSHOT (brief PASTED-10, 2026-12-28).

``synonyms``, ``display_synonyms``, ``wikidata_names`` and ``also_called`` are read from PubChem and Wikidata every week, and
a week moves a name on 10 to 120 molecules with no commit of ours. On 2026-12-28 PubChem took "Carplex" from silicon dioxide
and gave simeticone "Aligest Plus"; four tests in the two repositories compared those lists whole, so the refresh stopped,
the ETL's main was red and the brief runner could start nothing, with no wrong name on any page.

This test reads every test file (its syntax tree, nothing is run) and fails one that compares such a list of a REAL record
with a fixed list, or demands that a fixed name be on it. The web repository has the same guard (lib/moving-names.test.ts)."""
from __future__ import annotations

import ast
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELDS = {"synonyms", "display_synonyms", "wikidata_names", "also_called"}
SNAPSHOT = {"SNAP", "SNAPSHOTS", "SNAPSHOT"}                     # the names a test file gives the committed snapshot
PLAIN_CALLS = {"set", "list", "sorted", "tuple", "frozenset", "dict"}
HELD = "# held:"
INSTEAD = (
    "a weekly read moves this list with no commit of ours, so the test would stop a Monday refresh. Write instead: "
    "(1) the rule on fixed input: tests.fixtures.built_names(title, wikidata=[...], pubchem=[...]) runs the build's own "
    "steps and the names ledger, and its answer may be compared exactly; and (2) on the committed snapshot, only what must "
    "never be there (assert \"the bad name\" not in ...). A name our own seed holds in place (a title, a hand line) may be "
    f"demanded with `in` when the line says so: `{HELD} <which seed>`.")


def _walk(node: ast.AST):
    """``ast.walk`` that does not look inside a call to ``built_names``: what it returns is the test's own record, whatever
    it was given."""
    todo = [node]
    while todo:
        n = todo.pop()
        yield n
        if not (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "built_names"):
            todo += ast.iter_child_nodes(n)


def _mentions_snapshot(node: ast.AST) -> bool:
    return any((isinstance(n, ast.Name) and n.id in SNAPSHOT) or (isinstance(n, ast.Attribute) and n.attr in SNAPSHOT)
               or (isinstance(n, ast.Constant) and n.value == "snapshots") for n in _walk(node))


def _names(target: ast.AST):
    return [n.id for n in ast.walk(target) if isinstance(n, ast.Name)]


class _Scan:
    def __init__(self, src: str):
        self.lines, self.tree = src.splitlines(), ast.parse(src)
        self.loaders = {f.name for f in ast.walk(self.tree)
                        if isinstance(f, ast.FunctionDef) and not f.name.startswith("test_") and _mentions_snapshot(f)}
        # a helper that calls a loader is one (`_all()` over `_rec()`)
        for _ in range(3):
            self.loaders |= {f.name for f in ast.walk(self.tree) if isinstance(f, ast.FunctionDef)
                             and not f.name.startswith("test_") and self._calls_loader(f)}

    def _calls_loader(self, node: ast.AST) -> bool:
        return any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in self.loaders for n in _walk(node))

    def _real(self, node: ast.AST, live: set) -> bool:
        return (self._calls_loader(node) or _mentions_snapshot(node)
                or any(isinstance(n, ast.Name) and n.id in live for n in _walk(node)))

    def _live_names(self, fn: ast.AST) -> set:
        live: set = set()
        for _ in range(4):                                         # until nothing new: an alias of an alias
            for n in ast.walk(fn):
                pairs = []
                if isinstance(n, ast.Assign):
                    for t in n.targets:
                        if isinstance(t, ast.Tuple) and isinstance(n.value, ast.Tuple) and len(t.elts) == len(n.value.elts):
                            pairs += list(zip(t.elts, n.value.elts, strict=True))
                        else:
                            pairs.append((t, n.value))
                elif isinstance(n, (ast.For, ast.comprehension)):
                    pairs.append((n.target, n.iter))
                elif isinstance(n, (ast.NamedExpr, ast.AnnAssign)) and n.value is not None:
                    pairs.append((n.target, n.value))
                for t, v in pairs:
                    # only a record: a path, a count or a text of the snapshot is not one, but none carries a name field
                    if self._real(v, live) and isinstance(t, (ast.Name, ast.Tuple)):
                        live |= set(_names(t))
        return live

    def _is_list_of(self, node: ast.AST, live: set) -> bool:
        """``node`` reads one of the four lists off a real record (``rec("x")["synonyms"]``, ``m.get("also_called")``)."""
        for n in ast.walk(node):
            key = base = None
            if isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Constant):
                key, base = n.slice.value, n.value
            elif (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get" and n.args
                  and isinstance(n.args[0], ast.Constant)):
                key, base = n.args[0].value, n.func.value
            if isinstance(key, str) and key in FIELDS and self._real(base, live):
                return True
        return False

    def _fixed(self, node: ast.AST, live: set) -> bool:
        """A list the test itself states: a literal, or a name bound outside the record, in no more than a plain wrapper."""
        if self._real(node, live):
            return False
        calls = [n for n in ast.walk(node) if isinstance(n, ast.Call)]
        if any(not (isinstance(c.func, ast.Name) and c.func.id in PLAIN_CALLS)
               and not (isinstance(c.func, ast.Attribute) and c.func.attr in ("casefold", "lower")) for c in calls):
            return False
        return isinstance(node, (ast.List, ast.Set, ast.Tuple, ast.Name, ast.Subscript, ast.ListComp, ast.SetComp, ast.Call))

    def problems(self) -> list[tuple[int, str]]:
        out = []
        for fn in [n for n in ast.walk(self.tree) if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]:
            live = self._live_names(fn)
            for c in [n for n in ast.walk(fn) if isinstance(n, ast.Compare)]:
                sides = [c.left, *c.comparators]
                for i, op in enumerate(c.ops):
                    a, b = sides[i], sides[i + 1]
                    if isinstance(op, ast.Eq):
                        whole = [s for s in sides if self._is_list_of(s, live) and not isinstance(s, ast.Subscript)
                                 or (isinstance(s, ast.Subscript) and self._whole(s, live))]
                        if whole and any(self._fixed(s, live) for s in sides):
                            out.append((c.lineno, "compares a real record's name list with a fixed list"))
                            break
                    elif isinstance(op, (ast.In, ast.LtE)) and isinstance(a, (ast.Constant, ast.Set)) and self._is_list_of(b, live):
                        text = "\n".join(self.lines[c.lineno - 1: (c.end_lineno or c.lineno)])
                        if HELD not in text:
                            out.append((c.lineno, "demands a fixed name on a real record's name list"))
        return sorted(set(out))

    def _whole(self, s: ast.Subscript, live: set) -> bool:
        """The list itself, not one entry of it (``r["also_called"][0]``)."""
        return isinstance(s.slice, ast.Constant) and s.slice.value in FIELDS and self._real(s.value, live)


def problems(src: str) -> list[tuple[int, str]]:
    return _Scan(src).problems()


def test_no_test_demands_a_whole_name_list_or_a_fixed_name_of_the_committed_snapshot():
    bad = [f"tests/{f.name}:{line}: {what}" for f in sorted(HERE.glob("test_*.py")) if f.name != Path(__file__).name
           for line, what in problems(f.read_text())]
    assert not bad, "\n".join([*bad, "", INSTEAD])


LOADER = '''
SNAP = "x"
def _rec(slug):
    return json.loads((SNAP / f"{slug}.json").read_text())
def _all():
    return [_rec(s) for s in ("a", "b")]
'''


def test_the_guard_catches_the_tests_that_stopped_the_refresh_and_their_kin():
    for line in ('assert _rec("silicon-dioxide")["display_synonyms"] == ["Acticel", "Carplex", "Diatomaceous silica"]',
                 'r = _rec("simethicone"); assert r["display_synonyms"] == ["Mylanta Gas Relief"]',
                 'r = _rec("x"); assert ["a"] == r["synonyms"]',
                 'r = _rec("x"); assert set(r.get("wikidata_names") or []) == {"a"}',
                 'r = _rec("x"); assert sorted(r["also_called"]) == ["a", "b"]',
                 'r = _rec("x"); assert r["wikidata_names"] == []',
                 'WANT = ["a"]; r = _rec("x"); assert r["also_called"] == WANT',
                 'm = json.loads((SNAP / "molecules" / "x.json").read_text()); assert m["also_called"] == ["a"]',
                 'r = _rec("x"); assert "Dioxosilane" in r["synonyms"]',
                 'by = {m["slug"]: m for m in _all()}; assert by["x"]["synonyms"] == ["a"]'):
        found = problems(LOADER + "def test_x():\n    " + line.replace("; ", "\n    ") + "\n")
        assert found, line


def test_the_guard_lets_a_rule_through():
    for line in ('r = built_names("X", pubchem=["a"]); assert r["also_called"] == ["a"]',
                 'm = _rec("x"); b = built_names("X", props={"SMILES": m["isomeric_smiles"]}); assert b["synonyms"] == ["a"]',
                 'r = {"synonyms": ["a"]}; assert r["synonyms"] == ["a"]',
                 'r = _rec("x"); assert "bad" not in r["also_called"]',
                 'r = _rec("x"); assert r["also_called"] == judge(r, load())["shown"]',
                 'r = _rec("x"); assert r["title"] == "X" and r["cid"] == 1',
                 'r = _rec("x"); assert not [n for n in r["also_called"] if "USP" in n]',
                 'r = _rec("x"); assert "Chrome" in r["display_synonyms"]  # held: the title',
                 'r = _rec("x"); assert r["title_synonym"] in r["display_synonyms"]',
                 'for r in _all():\n        assert isinstance(r["also_called"], list)'):
        found = problems(LOADER + "def test_x():\n    " + line.replace("; ", "\n    ") + "\n")
        assert not found, (line, found)
