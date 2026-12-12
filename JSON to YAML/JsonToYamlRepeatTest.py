"""Repeatability tests for JSON to YAML/json_to_yaml.py (task R35-T005).

Run them with:  python3 work/R35-T005/check.py   (from the repository root)

json_to_yaml.py is a command-line script with no functions:
    python3 json_to_yaml.py <source.json>                -> prints the YAML
    python3 json_to_yaml.py <source.json> <target.yaml>  -> writes the YAML to the target
                                                            (never overwrites an existing file)

Everything outside the script that can change its result (its observable dependencies),
and how the tests control each one:
  1. the command-line arguments (sys.argv)              -> set by each test
  2. the current folder and the files in it             -> a fresh temporary folder per run
  3. the computer's default text encoding: open() used  -> the tests set it: UTF-8
     it for the source, as no encoding was given (L8      (macOS, Linux), cp1252 (Windows)
     before R35-T005; the source is now read as UTF-8)     or ASCII (POSIX locale)
  4. PyYAML's yaml.dump defaults (keys sorted, block    -> real PyYAML (version recorded);
     style, non-ASCII written as escapes)                  expected YAML written by hand
  5. standard output                                    -> captured
There is no clock, randomness, network, environment variable, user input or GUI.
DependencyTests checks that: it lists every module function and built-in the script
uses, and a run with clock, randomness, network and input blocked still succeeds.

Fresh state means a new Python process in a new empty folder, with a fixed
PYTHONHASHSEED and UTF-8 mode, so nothing from an earlier run or from this computer's
settings can leak in. To run several inputs one after another in the same process and
folder, and to set the default encoding, the script is run in-process with runpy;
`open` is then passed in as a global that applies the chosen default encoding (the test
seam - the script itself is not changed for it).

All literal inputs and expected outputs below were written by hand from the source and
PyYAML's documented defaults, before the source was edited. No expected value is made
by calling yaml.dump.
"""
import ast
import builtins
import io
import os
import random
import runpy
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "json_to_yaml.py")

try:
    import yaml
    YAML_VERSION = yaml.__version__
except ImportError:  # the tests then fail with this message; check.py exits 1
    YAML_VERSION = None

# Filled while the tests run; work/R35-T005/check.py writes them into the evidence file.
REPORT = []        # every check: {check, input, expected, actual, result}
SOURCE_LINES = {}  # precondition -> (file, [line numbers], code)
RUNS = []          # every run of the script: {test, how, args, exit code, stdout, files}

# ---------------------------------------------------------------------------
# Inputs and expected outputs (literal, written by hand)
# ---------------------------------------------------------------------------
# Smallest valid input: the empty JSON object, printed (no target).
# yaml.dump({}) is "{}\n" and print() adds one more "\n".
SMALLEST = {"files": {"empty.json": b"{}"}, "args": ["empty.json"]}
SMALLEST_EXPECTED = {"exit code": 0, "stdout": "{}\n\n", "stderr": "",
                     "files": {"empty.json": b"{}"}}

# Ordinary input: a small config file with every JSON type, keys not in order, and a
# non-ASCII letter (the "ë" in "Zoë" is stored as the 2 UTF-8 bytes C3 AB), written to
# a target file.
ORDINARY_JSON = ('{\n'
                 '  "name": "Zoë\'s app",\n'
                 '  "version": 2,\n'
                 '  "debug": false,\n'
                 '  "ratio": 0.5,\n'
                 '  "tags": ["web", "api"],\n'
                 '  "owner": {"name": "Ann", "email": null},\n'
                 '  "about": "Converts JSON to YAML"\n'
                 '}\n').encode("utf-8")
# Worked out by hand from yaml.dump's defaults: keys sorted (about, debug, name, owner,
# ratio, tags, version), block style, lists as "- item" at the key's indent, nested keys
# indented 2, null/false as null/false, and a non-ASCII string double-quoted with the
# letter written as the escape \xEB (it is U+00EB).
ORDINARY_YAML = (b"about: Converts JSON to YAML\n"
                 b"debug: false\n"
                 b"name: \"Zo\\xEB's app\"\n"
                 b"owner:\n"
                 b"  email: null\n"
                 b"  name: Ann\n"
                 b"ratio: 0.5\n"
                 b"tags:\n"
                 b"- web\n"
                 b"- api\n"
                 b"version: 2\n")
ORDINARY = {"files": {"ordinary.json": ORDINARY_JSON}, "args": ["ordinary.json", "ordinary.yaml"]}
ORDINARY_EXPECTED = {"exit code": 0, "stdout": "", "stderr": "",
                     "files": {"ordinary.json": ORDINARY_JSON, "ordinary.yaml": ORDINARY_YAML}}

# Another valid input, run before the fixtures to try to leave state behind.
OTHER = {"files": {"other.json": b'[1, "two", {"three": 3.0}]'}, "args": ["other.json"]}
OTHER_EXPECTED = {"exit code": 0, "stdout": "- 1\n- two\n- three: 3.0\n\n", "stderr": "",
                  "files": {"other.json": b'[1, "two", {"three": 3.0}]'}}

# Default encodings a computer may have: (name used by open(), where it is the default).
DEFAULT_ENCODINGS = [("utf-8", "macOS, Linux desktops"),
                     ("cp1252", "Windows (English)"),
                     ("ascii", "POSIX/C locale with UTF-8 mode off, e.g. some servers")]

# Each precondition: (description, file, code, how many lines, how the line is matched).
PRECONDITIONS = [
    ("PyYAML does the conversion",
     "json_to_yaml.py", "import yaml", 1, "exact"),
    ("the source path is the first argument",
     "json_to_yaml.py", "if len(sys.argv) > 1:", 1, "exact"),
    ("the source must exist; a relative path starts in the current folder",
     "json_to_yaml.py", "if os.path.exists(sys.argv[1]):", 1, "exact"),
    ("the source is opened as text; the encoding used here decides how its bytes are read",
     "json_to_yaml.py", 'sourcefile = open(sys.argv[1], "r"', 1, "starts with"),
    ("the JSON is parsed by the json module",
     "json_to_yaml.py", "contentsource = json.load(sourcefile)", 1, "exact"),
    ("a missing source is an error (then exit code 1)",
     "json_to_yaml.py", 'print("ERROR: " + sys.argv[1] + " not found")', 1, "exact"),
    ("the YAML comes from yaml.dump with its defaults",
     "json_to_yaml.py", "outs = yaml.dump(contentsource)", 1, "exact"),
    ("with no target, the YAML is printed (print adds one newline)",
     "json_to_yaml.py", "print(outs)", 1, "exact"),
    ("an existing target is never overwritten",
     "json_to_yaml.py", "elif os.path.exists(sys.argv[2]):", 1, "exact"),
    ("an existing target is an error (then exit code 1)",
     "json_to_yaml.py", 'print("ERROR: " + sys.argv[2] + " already exists")', 1, "exact"),
    ("otherwise the YAML is written to the target",
     "json_to_yaml.py", "target_file.write(outs)", 1, "exact"),
]


# ---------------------------------------------------------------------------
# Running the script
# ---------------------------------------------------------------------------
def write_files(folder, files):
    for name, data in files.items():
        with open(os.path.join(folder, name), "wb") as f:
            f.write(data)


def read_files(folder):
    """The whole folder: file name -> exact bytes."""
    found = {}
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if os.path.isdir(path):
            found[name] = "<folder>"
        else:
            with open(path, "rb") as f:
                found[name] = f.read()
    return found


def run_fresh_process(case, hash_seed, test):
    """Fresh state: a new Python process in a new empty folder holding only the case's files."""
    with tempfile.TemporaryDirectory() as folder:
        write_files(folder, case["files"])
        env = dict(os.environ, PYTHONHASHSEED=str(hash_seed), PYTHONUTF8="1")
        done = subprocess.run([sys.executable, SCRIPT] + case["args"], cwd=folder, env=env,
                              capture_output=True, timeout=60)
        result = {"exit code": done.returncode,
                  "stdout": done.stdout.decode("utf-8", "backslashreplace"),
                  "stderr": done.stderr.decode("utf-8", "backslashreplace"),
                  "files": read_files(folder)}
    RUNS.append({"test": test, "how": "fresh process, PYTHONHASHSEED=%d" % hash_seed,
                 "args": case["args"], "result": result})
    return result


def open_with_default_encoding(default):
    """open() as it behaves on a computer whose default text encoding is `default`."""
    def seam_open(file, mode="r", buffering=-1, encoding=None, *args, **kwargs):
        if "b" not in mode and encoding is None:
            encoding = default
        return builtins.open(file, mode, buffering, encoding, *args, **kwargs)
    return seam_open


@contextmanager
def in_folder(folder):
    old = os.getcwd()
    os.chdir(folder)
    try:
        yield
    finally:
        os.chdir(old)


def run_in_process(args, folder, test, default_encoding="utf-8"):
    """Run the script in this process with runpy, in `folder`, with open()'s default
    encoding set to `default_encoding`. Files already in the folder stay there."""
    out, err = io.StringIO(), io.StringIO()
    seam = {"open": open_with_default_encoding(default_encoding)}
    with in_folder(folder), mock.patch.object(sys, "argv", ["json_to_yaml.py"] + list(args)), \
            mock.patch.object(sys, "stdin", io.StringIO()), redirect_stdout(out), \
            redirect_stderr(err):
        try:
            runpy.run_path(SCRIPT, init_globals=seam, run_name="__main__")
            code = 0
        except SystemExit as stop:  # exit(1) in the script
            code = stop.code
        except Exception as error:
            code = "raised %s: %s" % (type(error).__name__, error)
    result = {"exit code": code, "stdout": out.getvalue(), "stderr": err.getvalue(),
              "files": read_files(folder)}
    RUNS.append({"test": test, "how": "in-process, default encoding %s" % default_encoding,
                 "args": list(args), "result": result})
    return result


def outside_names_used():
    """Every module function and built-in the script uses, read from its source (ast)."""
    with open(SCRIPT) as f:
        tree = ast.parse(f.read())
    imported = sorted(alias.name for node in ast.walk(tree) if isinstance(node, ast.Import)
                      for alias in node.names)
    assigned = {node.id for node in ast.walk(tree)
                if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store)}
    module_names, builtin_calls = set(), set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            parts, inner = [node.attr], node.value
            while isinstance(inner, ast.Attribute):
                parts.insert(0, inner.attr)
                inner = inner.value
            if isinstance(inner, ast.Name) and inner.id in imported:
                module_names.add(".".join([inner.id] + parts))
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                and node.func.id not in assigned:
            builtin_calls.add(node.func.id)
    # keep only the longest chain (os.path.exists, not also os.path)
    module_names = {n for n in module_names
                    if not any(m.startswith(n + ".") for m in module_names)}
    return {"imports": imported, "module names used": sorted(module_names),
            "built-ins called": sorted(builtin_calls)}


class RepeatTest(unittest.TestCase):
    def check(self, name, given, expected, actual):
        """Record expected vs actual for the evidence file, then assert."""
        REPORT.append({"check": name, "input": given, "expected": expected, "actual": actual,
                       "result": "PASS" if expected == actual else "FAIL"})
        self.assertEqual(expected, actual,
                         "%s: expected %r, actual %r" % (name, expected, actual))

    def check_run(self, label, given, expected, actual):
        for key in expected:
            self.check("%s: %s" % (label, key), given, expected[key], actual[key])


class PreconditionTests(RepeatTest):
    """Each precondition is named together with the source line(s) that set it up."""

    def test_each_precondition_is_set_up_by_its_source_lines(self):
        with open(SCRIPT) as f:
            lines = [line.strip() for line in f.read().splitlines()]
        for description, filename, code, count, how in PRECONDITIONS:
            found = [n for n, line in enumerate(lines, start=1)
                     if line == code or (how == "starts with" and line.startswith(code))]
            SOURCE_LINES[description] = (filename, found, code + (" ..." if how != "exact" else ""))
            self.check("precondition: " + description, code, count, len(found))


class DependencyTests(RepeatTest):
    """Every outside thing the script uses, and proof that nothing else is used."""

    def test_pyyaml_is_installed(self):
        version = tuple(int(p) for p in (YAML_VERSION or "0").split(".")[:2])
        self.check("PyYAML is installed (5.1 or newer: sorted keys and block style "
                   "are its defaults)", "import yaml", True, version >= (5, 1))

    def test_the_script_uses_only_these_outside_names(self):
        self.check("outside names the script uses", "json_to_yaml.py (read with ast)",
                   {"imports": ["json", "os", "sys", "yaml"],
                    "module names used": ["json.load", "os.path.exists", "sys.argv",
                                          "yaml.dump"],
                    "built-ins called": ["exit", "len", "open", "print"]},
                   outside_names_used())

    def test_no_clock_randomness_network_or_input_is_used(self):
        blocked = ["time.time", "time.time_ns", "time.monotonic", "time.perf_counter",
                   "random.random", "random.getrandbits", "os.urandom", "socket.socket",
                   "socket.create_connection", "urllib.request.urlopen", "builtins.input"]
        calls = []

        def blocker(name):
            def blocked_call(*args, **kwargs):
                calls.append(name)
                raise RuntimeError("blocked in this test: " + name)
            return blocked_call

        with tempfile.TemporaryDirectory() as folder:
            write_files(folder, SMALLEST["files"])
            run_in_process(SMALLEST["args"], folder, "warm-up")  # loads runpy's own imports
        with tempfile.TemporaryDirectory() as folder:
            write_files(folder, ORDINARY["files"])
            modules_before = set(sys.modules)
            patches = [mock.patch(name, blocker(name)) for name in blocked]
            for p in patches:
                p.start()
            try:
                actual = run_in_process(ORDINARY["args"], folder, "blocked")
            finally:
                for p in reversed(patches):
                    p.stop()
            new_modules = sorted(set(sys.modules) - modules_before)
        given = "ordinary input, with %s blocked" % ", ".join(blocked)
        self.check("blocked: calls to clock, randomness, network or input", given, [], calls)
        self.check("blocked: modules imported during the run", given, [], new_modules)
        self.check_run("blocked: ordinary input", given, ORDINARY_EXPECTED, actual)


class FixtureTests(RepeatTest):
    """The smallest and the ordinary input, each in fresh state, against literal values."""

    def test_smallest_input(self):
        actual = run_fresh_process(SMALLEST, 0, "smallest input")
        self.check_run("smallest input", SMALLEST, SMALLEST_EXPECTED, actual)

    def test_ordinary_input(self):
        actual = run_fresh_process(ORDINARY, 0, "ordinary input")
        self.check_run("ordinary input", ORDINARY, ORDINARY_EXPECTED, actual)


class RepeatabilityTests(RepeatTest):
    """The same input twice in fresh state, and after other runs: always the same result."""

    def test_same_input_twice_in_fresh_state(self):
        for label, case, expected in [("smallest", SMALLEST, SMALLEST_EXPECTED),
                                      ("ordinary", ORDINARY, ORDINARY_EXPECTED)]:
            first = run_fresh_process(case, 1, "twice in fresh state")
            second = run_fresh_process(case, 2, "twice in fresh state")
            self.check_run("%s, fresh run 1" % label, case, expected, first)
            self.check("%s, fresh run 2 = fresh run 1" % label, case, first, second)

    def test_earlier_runs_cannot_alter_a_later_result(self):
        # One process, one folder: other valid inputs run first and leave a file behind.
        with tempfile.TemporaryDirectory() as folder:
            write_files(folder, dict(SMALLEST["files"], **ORDINARY["files"], **OTHER["files"]))
            sources = read_files(folder)
            test = "after other runs"
            other = run_in_process(OTHER["args"], folder, test)
            other_to_file = run_in_process(OTHER["args"] + ["other.yaml"], folder, test)
            ordinary = run_in_process(ORDINARY["args"], folder, test)
            smallest = run_in_process(SMALLEST["args"], folder, test)
            again = run_in_process(SMALLEST["args"], folder, test)
            files = read_files(folder)
        given = "in one process and folder: other -> other to other.yaml -> ordinary " \
                "-> smallest -> smallest"
        self.check("first: other input printed", given, OTHER_EXPECTED["stdout"], other["stdout"])
        self.check("then: other input written", given,
                   (0, b"- 1\n- two\n- three: 3.0\n"),
                   (other_to_file["exit code"], other_to_file["files"]["other.yaml"]))
        self.check("later: ordinary input, exit code and output", given,
                   (0, "", ORDINARY_YAML),
                   (ordinary["exit code"], ordinary["stdout"], ordinary["files"]["ordinary.yaml"]))
        self.check("later: smallest input, exit code and output", given,
                   (0, SMALLEST_EXPECTED["stdout"]), (smallest["exit code"], smallest["stdout"]))
        self.check("later: smallest input again", given, smallest["stdout"], again["stdout"])
        self.check("every source file is unchanged", given, sources,
                   {name: files[name] for name in sources})
        self.check("only the two target files were added", given,
                   ["ordinary.yaml", "other.yaml"], sorted(set(files) - set(sources)))

    def test_an_existing_target_is_never_overwritten(self):
        # The file system is the one state that is meant to carry over: a target written
        # by an earlier run is kept, and the later run refuses with exit code 1.
        with tempfile.TemporaryDirectory() as folder:
            write_files(folder, ORDINARY["files"])
            first = run_in_process(ORDINARY["args"], folder, "existing target")
            second = run_in_process(ORDINARY["args"], folder, "existing target")
        self.check_run("first run", ORDINARY, ORDINARY_EXPECTED, first)
        self.check_run("second run, same target", ORDINARY,
                       {"exit code": 1, "stdout": "ERROR: ordinary.yaml already exists\n",
                        "stderr": "", "files": ORDINARY_EXPECTED["files"]}, second)


class EncodingTests(RepeatTest):
    """The same JSON file must give the same YAML whatever the computer's default encoding.
    JSON text is UTF-8 (RFC 8259), so ORDINARY_YAML is the right result everywhere."""

    def test_the_default_encoding_does_not_change_the_result(self):
        for encoding, where in DEFAULT_ENCODINGS:
            with self.subTest(encoding=encoding), tempfile.TemporaryDirectory() as folder:
                write_files(folder, ORDINARY["files"])
                actual = run_in_process(ORDINARY["args"], folder, "default encoding",
                                        default_encoding=encoding)
                self.check("default encoding %s (%s): exit code, ordinary.yaml"
                           % (encoding, where), ORDINARY, (0, ORDINARY_YAML),
                           (actual["exit code"], actual["files"].get("ordinary.yaml")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
