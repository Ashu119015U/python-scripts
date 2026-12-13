#!/usr/bin/env python3
"""R35-T007 check: run the EmailSender worked-example tests and save evidence.

Usage, from the repository root:
    python3 work/R35-T007/check.py              -> writes work/R35-T007/results.md
    python3 work/R35-T007/check.py --baseline   -> writes work/R35-T007/baseline.md
                                                   (run this before editing Birthday-Manager.py)

It runs only Automating Emails/BirthdayManagerTest.py with unittest (the test framework
the repository's existing tests use). That file imports only Birthday-Manager.py, sends
no email (a fake SMTP_SSL and an in-memory sender are used), and writes files only in
temporary folders.

It also runs the worked example in EmailSender's docstring (with doctest) and checks
that its displayed output is what the code really prints. Before the docstring is
written, those checks fail: that is the expected baseline.

Dependencies: none beyond Python 3 (Birthday-Manager.py imports only ssl, smtplib, csv
and abc, which come with Python).

Exit code: 0 only if at least one test ran and every test passed; otherwise 1.
"""
import datetime
import io
import os
import platform
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
TEST_DIR = os.path.join(REPO, "Automating Emails")
TEST_FILE = "BirthdayManagerTest.py"
TEST_MODULE = "BirthdayManagerTest"


def cell(value):
    """One markdown table cell: repr() keeps newlines visible."""
    text = value if isinstance(value, str) and "\n" not in value else repr(value)
    return "`%s`" % text.replace("|", "\\|").replace("`", "'")


def step(entry):
    """One trace step on one line, with each message shortened to its first line."""
    name, args, result = entry
    short = lambda v: (v.split("\n")[0] + " ...") if isinstance(v, str) and "\n" in v else v
    shown_args = ", ".join(repr(short(a)) for a in args)
    return "%s(%s) -> %r" % (name, shown_args, short(result) if result is not None else None)


def source_lines(module):
    for description, (filename, lines, code) in module.SOURCE_LINES.items():
        where = ", ".join("%s:L%d" % (filename, n) for n in lines) or "NOT FOUND"
        yield description, where, code


def write_evidence(path, run_label, command, result, log, module):
    passed = result.testsRun - len(result.failures) - len(result.errors)
    status = "PASS" if result.wasSuccessful() and result.testsRun > 0 else "FAIL"
    out = []
    out.append("# R35-T007 evidence: EmailSender worked example\n")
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
    out.append("| unittest, doctest | standard library of this Python |")
    out.append("| third-party packages | none needed |")

    if module is None:
        out.append("\nThe test module could not be loaded; see the unittest output below.")
    else:
        out.append("\n## Preconditions and the source lines that set each one up\n")
        out.append("| precondition | source line(s) | code |\n|---|---|---|")
        for description, where, code in source_lines(module):
            out.append("| %s | %s | %s |" % (description, where, cell(code)))

        out.append("\n## Inputs (fixtures)\n")
        out.append("- **smallest**: birthday file %s" % cell(module.SMALLEST["file"]))
        out.append("- **ordinary**: birthday file %s" % cell(module.ORDINARY["file"]))
        out.append("- every file is written to a fresh temporary folder; the sender is "
                   "`OutboxSender`, which keeps each email in a list")

        for name, fixture in [("smallest", module.SMALLEST), ("ordinary", module.ORDINARY)]:
            out.append("\n## Trace, %s input: worked out by hand vs recorded\n" % name)
            out.append("| # | worked out by hand (before editing) | recorded | match |")
            out.append("|---|---|---|---|")
            actual = module.TRACES.get(name, [])
            for i in range(max(len(fixture["trace"]), len(actual))):
                exp = fixture["trace"][i] if i < len(fixture["trace"]) else None
                act = actual[i] if i < len(actual) else None
                out.append("| %d | %s | %s | %s |" % (
                    i + 1, cell(step(exp)) if exp else "(none)",
                    cell(step(act)) if act else "(none)", "yes" if exp == act else "**NO**"))
            out.append("\nFinal result (what the EmailSender received): %s"
                       % cell(fixture["outbox"]))

        out.append("\n## Docstring example (EmailSender.__doc__, run with doctest)\n")
        if module.DOCTEST:
            d = module.DOCTEST
            out.append("- examples found: %d, run: %d, shown output different from real "
                       "output: %d" % (d["examples"], d["tried"], d["failed"]))
            out.append("- files left in the working folder: %s" % cell(d["left_behind"]))
            if d["log"]:
                out.append("\ndoctest report:\n\n```\n%s```" % d["log"])
        else:
            out.append("- not run")

        out.append("\n## Expected vs actual\n")
        out.append("| check | input | expected | actual | result |\n|---|---|---|---|---|")
        for row in module.REPORT:
            expected, actual = row["expected"], row["actual"]
            if isinstance(expected, list) and expected and isinstance(expected[0], tuple) \
                    and len(expected[0]) == 3 and expected[0][0] == "load_birthdays":
                expected = "%d steps (table above)" % len(expected)
                actual = "%d steps (table above)" % len(actual) if isinstance(actual, list) \
                    else actual
            out.append("| %s | %s | %s | %s | %s |" % (
                row["check"], cell(row["input"]), cell(expected), cell(actual),
                row["result"]))

    out.append("\n## unittest output\n")
    out.append("```\n%s```" % log)
    with open(path, "w") as f:
        f.write("\n".join(out) + "\n")


def main():
    baseline = "--baseline" in sys.argv[1:]
    command = "python3 work/R35-T007/check.py" + (" --baseline" if baseline else "")
    out_file = os.path.join(HERE, "baseline.md" if baseline else "results.md")
    run_label = ("baseline, before Birthday-Manager.py was edited" if baseline
                 else "final, after the docstring example was added")

    suite = unittest.defaultTestLoader.discover(TEST_DIR, pattern=TEST_FILE,
                                                top_level_dir=TEST_DIR)
    log = io.StringIO()
    result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    print(log.getvalue(), end="")

    module = sys.modules.get(TEST_MODULE)
    if module is not None:
        print("Preconditions (source lines):")
        for description, where, code in source_lines(module):
            print("  %-24s %s\n  %24s <- %s" % (where, code, "", description))
        for name in ("smallest", "ordinary"):
            print("\nTrace, %s input:" % name)
            for entry in module.TRACES.get(name, []):
                print("  " + step(entry))
        if module.DOCTEST:
            d = module.DOCTEST
            print("\nDocstring example: %d examples, %d run, %d wrong"
                  % (d["examples"], d["tried"], d["failed"]))

    write_evidence(out_file, run_label, command, result, log.getvalue(), module)
    print("\nCommand: %s" % command)
    print("Tests run: %d (nonzero required)" % result.testsRun)
    print("Evidence saved to %s" % os.path.relpath(out_file, REPO))

    ok = result.wasSuccessful() and result.testsRun > 0
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
