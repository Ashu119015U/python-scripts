#!/usr/bin/env python3
"""R35-T003 check: run the send_email reference-comparison tests and save evidence.

Usage, from the repository root:
    python3 work/R35-T003/check.py              -> writes work/R35-T003/results.md
    python3 work/R35-T003/check.py --baseline   -> writes work/R35-T003/baseline.md
                                                   (run this before editing main.py)

It runs only Automate Emails Daily/SendEmailReferenceTest.py with unittest (the test framework the
repository's existing tests use). The SMTP server is replaced by a fake server and
attachments are files in a temporary folder, so nothing is sent and no password is
needed. Automate Emails Daily needs no third-party packages.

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
TEST_DIR = os.path.join(REPO, "Automate Emails Daily")
TEST_FILE = "SendEmailReferenceTest.py"
TEST_MODULE = "SendEmailReferenceTest"


def cell(value):
    """One markdown table cell: repr() keeps newlines, tabs and spaces visible."""
    text = value if isinstance(value, str) and "\n" not in value and "\t" not in value \
        else repr(value)
    return "`%s`" % text.replace("|", "\\|").replace("`", "'")


def write_evidence(path, run_label, command, result, log, module):
    passed = result.testsRun - len(result.failures) - len(result.errors)
    status = "PASS" if result.wasSuccessful() and result.testsRun > 0 else "FAIL"
    out = []
    out.append("# R35-T003 evidence: send_email reference-comparison tests\n")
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
    out.append("| third-party packages | none needed |")

    if module is None:
        out.append("\nThe test module could not be loaded; see the unittest output below.")
    else:
        out.append("\n## Preconditions and the source lines that set each one up\n")
        out.append("| precondition | source line(s) | code |\n|---|---|---|")
        for description, (filename, lines, code) in module.SOURCE_LINES.items():
            where = ", ".join("%s:L%d" % (filename, n) for n in lines) or "NOT FOUND"
            out.append("| %s | %s | %s |" % (description, where, cell(code)))

        out.append("\n## Inputs (fixtures)\n")
        out.append("- **smallest**: %s" % cell(module.SMALLEST))
        out.append("- **ordinary** (main.py's example usage, files present): %s"
                   % cell(module.ORDINARY))
        out.append("- SMTP: `smtplib.SMTP` is replaced by a fake server that records calls")
        out.append("- files: attachments are created in a fresh temporary folder: %s"
                   % cell(sorted(module.FILES)) + " (`missing.pdf` is never created)")

        out.append("\n## The %d reference-comparison inputs\n" % len(module.CASES))
        out.append("Every case: sender `me@example.com`, name `Me Sender`, password "
                   "`app-password`; body `<p>Hello</p>` if HTML else `Hello`.\n")
        out.append("| case | receivers | is_html | attachments | subject |\n|---|---|---|---|---|")
        for number, case in enumerate(module.CASES, start=1):
            out.append("| %02d | %s | %s | %s | %s |" % (
                number, cell(case["receiver_emails"]), case["is_html"],
                cell(case["attachments"]), cell(case.get("email_subject", "(default)"))))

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
    command = "python3 work/R35-T003/check.py" + (" --baseline" if baseline else "")
    out_file = os.path.join(HERE, "baseline.md" if baseline else "results.md")
    run_label = ("baseline, before main.py was edited" if baseline
                 else "final, after the fix and the source documentation")

    suite = unittest.defaultTestLoader.discover(TEST_DIR, pattern=TEST_FILE,
                                                top_level_dir=TEST_DIR)
    log = io.StringIO()
    result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    print(log.getvalue(), end="")

    module = sys.modules.get(TEST_MODULE)
    if module is not None:
        print("Preconditions (source lines):")
        for description, (filename, lines, code) in module.SOURCE_LINES.items():
            where = ", ".join("%s:L%d" % (filename, n) for n in lines) or "NOT FOUND"
            print("  %-34s %s  <- %s" % (where, code, description))

    write_evidence(out_file, run_label, command, result, log.getvalue(), module)
    print("\nCommand: %s" % command)
    print("Tests run: %d (nonzero required)" % result.testsRun)
    print("Evidence saved to %s" % os.path.relpath(out_file, REPO))

    ok = result.wasSuccessful() and result.testsRun > 0
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
