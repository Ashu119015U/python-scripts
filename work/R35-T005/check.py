#!/usr/bin/env python3
"""R35-T005 check: run the JSON to YAML repeatability tests and save evidence.

Usage, from the repository root:
    python3 work/R35-T005/check.py              -> writes work/R35-T005/results.md
    python3 work/R35-T005/check.py --baseline   -> writes work/R35-T005/baseline.md
                                                   (run this before editing json_to_yaml.py)

It runs only JSON to YAML/JsonToYamlRepeatTest.py with unittest (the test framework the
repository's existing tests use). That file runs only json_to_yaml.py, each time in a
fresh temporary folder, so no network, account or GUI is involved.

Dependencies: json_to_yaml.py imports one package, PyYAML (5.1 or newer):
    python3 -m pip install pyyaml
The check looks for it first. If it is missing it prints that, and how to install it,
and exits 1 without running the tests.

Exit code: 0 only if at least one test ran and every test passed; otherwise 1.
"""
import datetime
import importlib
import io
import locale
import os
import platform
import sys
import textwrap
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
TEST_DIR = os.path.join(REPO, "JSON to YAML")
TEST_FILE = "JsonToYamlRepeatTest.py"
TEST_MODULE = "JsonToYamlRepeatTest"

# The package json_to_yaml.py imports (L5 of the original file): (import name, pip package).
REQUIRED = [("yaml", "pyyaml")]


def missing_dependencies():
    """[(pip package, reason)] for each required package that cannot be imported."""
    missing = []
    for module, package in REQUIRED:
        try:
            importlib.import_module(module)
        except ImportError as error:
            missing.append((package, "%s: %s" % (type(error).__name__, error)))
    return missing


def cell(value):
    """One markdown table cell: repr() keeps newlines, tabs, spaces and bytes visible."""
    text = value if isinstance(value, str) and "\n" not in value and "\t" not in value \
        else repr(value)
    return "`%s`" % text.replace("|", "\\|").replace("`", "'")


def source_lines(module):
    for description, (filename, lines, code) in module.SOURCE_LINES.items():
        where = ", ".join("%s:L%d" % (filename, n) for n in lines) or "NOT FOUND"
        yield description, where, code


def default_encoding():
    getter = getattr(locale, "getencoding", None)  # Python 3.11+
    return getter() if getter else locale.getpreferredencoding(False)


def write_evidence(path, run_label, command, result, log, module):
    passed = result.testsRun - len(result.failures) - len(result.errors)
    status = "PASS" if result.wasSuccessful() and result.testsRun > 0 else "FAIL"
    out = []
    out.append("# R35-T005 evidence: JSON to YAML repeatability tests\n")
    out.append("- Run: %s" % run_label)
    out.append("- Command: `%s`" % command)
    out.append("- Date (UTC): %s" % datetime.datetime.now(datetime.timezone.utc)
               .strftime("%Y-%m-%d %H:%M:%S"))
    out.append("- Tests run: %d, passed: %d, failures: %d, errors: %d -> **%s**\n"
               % (result.testsRun, passed, len(result.failures), len(result.errors), status))

    out.append("## Tool versions\n")
    out.append("| tool | version |\n|---|---|")
    out.append("| python | %s |" % platform.python_version())
    out.append("| platform | %s |" % platform.platform())
    out.append("| PyYAML | %s |" % (getattr(module, "YAML_VERSION", None) or "NOT INSTALLED"))
    out.append("| this computer's default text encoding | %s |" % default_encoding())

    if module is None:
        out.append("\nThe test module could not be loaded; see the unittest output below.")
    else:
        out.append("\n## Observable dependencies and how the tests control them\n")
        block = module.__doc__.split("and how the tests control each one:")[1] \
            .split("Fresh state means")[0]
        out.append("```\n%s\n```" % textwrap.dedent(block).strip("\n"))

        out.append("\n## Preconditions and the source lines that set each one up\n")
        out.append("| precondition | source line(s) | code |\n|---|---|---|")
        for description, where, code in source_lines(module):
            out.append("| %s | %s | %s |" % (description, where, cell(code)))

        out.append("\n## Inputs (fixtures)\n")
        for name, case in [("smallest", module.SMALLEST), ("ordinary", module.ORDINARY),
                           ("other (run first, to try to leave state behind)", module.OTHER)]:
            out.append("- **%s**: arguments %s" % (name, cell(case["args"])))
            for filename, data in case["files"].items():
                out.append("  - `%s` (%d bytes, UTF-8): %s"
                           % (filename, len(data), cell(data.decode("utf-8"))))
        out.append("- expected `ordinary.yaml`, written by hand: %s" % cell(module.ORDINARY_YAML))
        out.append("- default encodings tried: %s"
                   % ", ".join("`%s` (%s)" % pair for pair in module.DEFAULT_ENCODINGS))

        out.append("\n## Every run of the script\n")
        out.append("| test | how | arguments | exit code | stdout | files written |")
        out.append("|---|---|---|---|---|---|")
        for run in module.RUNS:
            r = run["result"]
            written = {name: data for name, data in r["files"].items()
                       if not name.endswith(".json")}
            out.append("| %s | %s | %s | %s | %s | %s |" % (
                run["test"], run["how"], cell(run["args"]), cell(r["exit code"]),
                cell(r["stdout"]), cell(written)))

        out.append("\n## Expected vs actual\n")
        out.append("| check | input | expected | actual | result |\n|---|---|---|---|---|")
        for row in module.REPORT:
            out.append("| %s | %s | %s | %s | %s |" % (
                row["check"], cell(row["input"]), cell(row["expected"]),
                cell(row["actual"]), row["result"]))

    out.append("\n## unittest output\n")
    out.append("```\n%s```" % log)
    with open(path, "w") as f:
        f.write("\n".join(out) + "\n")


def main():
    baseline = "--baseline" in sys.argv[1:]
    command = "python3 work/R35-T005/check.py" + (" --baseline" if baseline else "")
    out_file = os.path.join(HERE, "baseline.md" if baseline else "results.md")
    run_label = ("baseline, before json_to_yaml.py was edited" if baseline
                 else "final, after the fix and the source documentation")

    missing = missing_dependencies()
    if missing:
        print("Cannot run the R35-T005 checks: json_to_yaml.py needs a package that is not")
        print("installed for this Python (%s):" % sys.executable)
        for package, reason in missing:
            print("  - %-15s (%s)" % (package, reason))
        print("\nInstall it, then run the check again:")
        print("    python3 -m pip install %s" % " ".join(p for _, p in REQUIRED))
        print("\nCommand: %s" % command)
        print("Tests run: 0 (no test was run; nonzero required). No evidence file was written.")
        print("RESULT: FAIL (missing dependency)")
        return 1

    suite = unittest.defaultTestLoader.discover(TEST_DIR, pattern=TEST_FILE,
                                                top_level_dir=TEST_DIR)
    log = io.StringIO()
    result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    print(log.getvalue(), end="")

    module = sys.modules.get(TEST_MODULE)
    if module is not None:
        print("Preconditions (source lines):")
        for description, where, code in source_lines(module):
            print("  %-22s %s  <- %s" % (where, code, description))
        print("\nDefault encoding results (ordinary input):")
        for run in module.RUNS:
            if run["test"] == "default encoding":
                r = run["result"]
                print("  %-34s exit %s, ordinary.yaml %s" % (
                    run["how"], r["exit code"] if isinstance(r["exit code"], int) else
                    r["exit code"].split(":")[0],
                    "as expected" if r["files"].get("ordinary.yaml") == module.ORDINARY_YAML
                    else "WRONG: %r" % (r["files"].get("ordinary.yaml"),)))

    write_evidence(out_file, run_label, command, result, log.getvalue(), module)
    print("\nCommand: %s" % command)
    print("Tests run: %d (nonzero required)" % result.testsRun)
    print("Evidence saved to %s" % os.path.relpath(out_file, REPO))

    ok = result.wasSuccessful() and result.testsRun > 0
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
