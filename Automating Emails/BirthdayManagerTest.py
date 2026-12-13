"""Worked-example tests for EmailSender in Automating Emails/Birthday-Manager.py
(task R35-T007: executable documentation).

Run them with:  python3 work/R35-T007/check.py   (from the repository root)

EmailSender (L7) is an abstract class with one method, send_email(recipient, message).
The program uses it in one place: BirthdayNotifier.notify_birthdays() reads the birthday
file and calls email_sender.send_email(email, message) once per row. GmailEmailSender is
the real sender (smtp.gmail.com).

These tests follow one birthday file from input, through each intermediate state, to the
final send_email calls, and compare every state with values worked out by hand. The
input, expected values and expected trace below were all written before the source was
edited. The last group runs the example in EmailSender's docstring and checks that it
shows those same hand-calculated results.

What the tests control:
  - network: no email is sent. The examples use OutboxSender, which keeps each email in
    a list. GmailEmailSender is run only against a fake smtplib.SMTP_SSL that records
    calls; any other use of SMTP_SSL fails the test.
  - files:   every birthday file is written to a fresh temporary folder. The shipped
    birthday.csv is only copied, never changed.
  - clock:   nothing to control; the code never reads the date (dob is unpacked at the
    loop, L70, and not used).
  - keyboard: main() and its input() prompts are not used.
No third-party package is needed.
"""
import doctest
import importlib.util
import inspect
import os
import shutil
import smtplib
import ssl
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "Birthday-Manager.py")
SHIPPED_CSV = os.path.join(HERE, "birthday.csv")

# Filled while the tests run; work/R35-T007/check.py writes them into the evidence file.
REPORT = []        # every check: {check, input, expected, actual, result}
SOURCE_LINES = {}  # precondition -> (file, [line numbers], code)
TRACES = {}        # fixture name -> recorded trace
DOCTEST = {}       # what running EmailSender's docstring example gave


def load_module():
    """Import Birthday-Manager.py (the name has a hyphen, so `import` cannot be used).
    The file only calls main() under `if __name__ == "__main__":`, so nothing runs."""
    spec = importlib.util.spec_from_file_location("birthday_manager", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bm = load_module()


class OutboxSender(bm.EmailSender):
    """The smallest working EmailSender: keeps each email instead of sending it."""

    def __init__(self):
        self.outbox = []

    def send_email(self, recipient, message):
        self.outbox.append((recipient, message))


# ---------------------------------------------------------------------------
# Inputs and expected results (literal, worked out by hand from the source)
# ---------------------------------------------------------------------------
HEADER = "first_name,last_name,email,dob\n"

def birthday_text(first_name):
    """BirthdayMessage.create_message (L27-32), written out by hand."""
    return ("Hi " + first_name + ",\n\n"
            "I wish you a very Happy Birthday.\n\n"
            "I hope you had a great day.")

JOHN_MESSAGE = "Hi John,\n\nI wish you a very Happy Birthday.\n\nI hope you had a great day."

# Smallest valid input: a header row and one person (the person in the shipped file).
SMALLEST = {
    "file": HEADER + "John,Smith,jsmith@example.com,01011990\n",
    # state 1: load_birthdays() skips the header (L42) and returns the other rows
    "rows": [["John", "Smith", "jsmith@example.com", "01011990"]],
    # states 2 and 3, in order: build the message from column 1, send it to column 3
    "trace": [
        ("load_birthdays", (), [["John", "Smith", "jsmith@example.com", "01011990"]]),
        ("create_message", ("John",), JOHN_MESSAGE),
        ("send_email", ("jsmith@example.com", JOHN_MESSAGE), None),
    ],
    # final result: what the EmailSender received
    "outbox": [("jsmith@example.com", JOHN_MESSAGE)],
}

# Ordinary input: a header row and three people.
ORDINARY = {
    "file": HEADER + "Ann,Lee,ann@example.com,02031995\n"
                     "Ravi,Kumar,ravi@example.com,15081990\n"
                     "Meera,Iyer,meera@example.com,30121988\n",
    "rows": [["Ann", "Lee", "ann@example.com", "02031995"],
             ["Ravi", "Kumar", "ravi@example.com", "15081990"],
             ["Meera", "Iyer", "meera@example.com", "30121988"]],
    "trace": [
        ("load_birthdays", (), [["Ann", "Lee", "ann@example.com", "02031995"],
                                ["Ravi", "Kumar", "ravi@example.com", "15081990"],
                                ["Meera", "Iyer", "meera@example.com", "30121988"]]),
        ("create_message", ("Ann",), "Hi Ann,\n\nI wish you a very Happy Birthday.\n\n"
                                     "I hope you had a great day."),
        ("send_email", ("ann@example.com", "Hi Ann,\n\nI wish you a very Happy Birthday."
                        "\n\nI hope you had a great day."), None),
        ("create_message", ("Ravi",), "Hi Ravi,\n\nI wish you a very Happy Birthday.\n\n"
                                      "I hope you had a great day."),
        ("send_email", ("ravi@example.com", "Hi Ravi,\n\nI wish you a very Happy Birthday."
                        "\n\nI hope you had a great day."), None),
        ("create_message", ("Meera",), "Hi Meera,\n\nI wish you a very Happy Birthday.\n\n"
                                       "I hope you had a great day."),
        ("send_email", ("meera@example.com", "Hi Meera,\n\nI wish you a very Happy Birthday."
                        "\n\nI hope you had a great day."), None),
    ],
    "outbox": [("ann@example.com", birthday_text("Ann")),
               ("ravi@example.com", birthday_text("Ravi")),
               ("meera@example.com", birthday_text("Meera"))],
}

# The real sender, with the values main() uses (L76-77). Expected calls on SMTP_SSL:
GMAIL = {"sender": "you@example.com", "password": "examplePassword"}
GMAIL_CALLS = [
    ("SMTP_SSL", "smtp.gmail.com", 465, "an ssl.SSLContext"),
    ("login", "you@example.com", "examplePassword"),
    ("sendmail", "you@example.com", "jsmith@example.com", JOHN_MESSAGE),
    ("close",),
]

# Each precondition, with the source line that sets it up. (description, exact code)
PRECONDITIONS = [
    ("EmailSender is an abstract class", "class EmailSender(ABC):"),
    ("send_email(recipient, message) must be defined by a subclass", "@abstractmethod"),
    ("row 1 of the birthday file is always skipped as the header", "next(reader)"),
    ("each row is unpacked into exactly 4 values", "for fname, lname, email, dob in birthdays:"),
    ("the message is built from column 1 (first name)",
     "message = BirthdayMessage.create_message(fname)"),
    ("send_email gets column 3 (email) and the message, once per row",
     "self.email_sender.send_email(email, message)"),
    ("the real sender connects to smtp.gmail.com:465 (faked here)",
     'with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as server:'),
    ("remove_birthday rebuilds the file from an empty list",
     "updated_lines = []"),
]


def traced_run(file_text):
    """Write `file_text` to a fresh folder, run BirthdayNotifier with an OutboxSender,
    and record every intermediate step: the rows loaded, each message built, each send."""
    trace = []
    sender = OutboxSender()
    real_send = sender.send_email

    def send_email(recipient, message):
        trace.append(("send_email", (recipient, message), real_send(recipient, message)))

    real_create = bm.BirthdayMessage.create_message

    def create_message(fname):
        message = real_create(fname)
        trace.append(("create_message", (fname,), message))
        return message

    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "birthday.csv")
        with open(path, "w", newline="") as f:
            f.write(file_text)
        manager = bm.BirthdayListManager(path)
        real_load = manager.load_birthdays

        def load_birthdays():
            rows = real_load()
            trace.append(("load_birthdays", (), [list(row) for row in rows]))
            return rows

        manager.load_birthdays = load_birthdays
        sender.send_email = send_email
        with mock.patch.object(bm.BirthdayMessage, "create_message", create_message):
            bm.BirthdayNotifier(sender, manager).notify_birthdays()
    return trace, sender.outbox


class FakeSMTP_SSL:
    """Stands in for smtplib.SMTP_SSL: records calls, never opens a connection."""
    calls = []

    def __init__(self, host, port, context=None):
        FakeSMTP_SSL.calls.append(("SMTP_SSL", host, port,
                                   "an ssl.SSLContext" if isinstance(context, ssl.SSLContext)
                                   else repr(context)))

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        FakeSMTP_SSL.calls.append(("close",))
        return False

    def login(self, user, password):
        FakeSMTP_SSL.calls.append(("login", user, password))

    def sendmail(self, from_addr, to_addr, msg):
        FakeSMTP_SSL.calls.append(("sendmail", from_addr, to_addr, msg))


class EmailSenderTest(unittest.TestCase):
    def setUp(self):
        # No test may reach the network: the real SMTP_SSL is replaced for every test.
        patcher = mock.patch("smtplib.SMTP_SSL",
                             side_effect=AssertionError("real SMTP_SSL used"))
        patcher.start()
        self.addCleanup(patcher.stop)

    def check(self, name, given, expected, actual):
        """Record expected vs actual for the evidence file, then assert."""
        REPORT.append({"check": name, "input": given, "expected": expected, "actual": actual,
                       "result": "PASS" if expected == actual else "FAIL"})
        self.assertEqual(expected, actual,
                         "%s: expected %r, actual %r" % (name, expected, actual))


class PreconditionTests(EmailSenderTest):
    """Each precondition is named together with the source line that sets it up."""

    def test_each_precondition_is_set_up_by_a_source_line(self):
        with open(SCRIPT) as f:
            lines = [line.split("  #")[0].strip() for line in f.read().splitlines()]
        for description, code in PRECONDITIONS:
            found = [n for n, line in enumerate(lines, start=1) if line == code]
            SOURCE_LINES[description] = ("Birthday-Manager.py", found, code)
            self.check("precondition: " + description, code, 1, len(found))


class InterfaceTests(EmailSenderTest):
    """What EmailSender itself promises."""

    def test_email_sender_cannot_be_created_directly(self):
        with self.assertRaises(TypeError) as caught:
            bm.EmailSender()
        self.check("EmailSender() raises", "EmailSender()", "TypeError",
                   type(caught.exception).__name__)

    def test_the_only_method_to_define_is_send_email_recipient_message(self):
        self.check("abstract methods", "EmailSender",
                   ["send_email"], sorted(bm.EmailSender.__abstractmethods__))
        self.check("send_email parameters", "EmailSender.send_email",
                   ["self", "recipient", "message"],
                   list(inspect.signature(bm.EmailSender.send_email).parameters))

    def test_a_subclass_that_defines_send_email_works(self):
        class Incomplete(bm.EmailSender):
            pass
        with self.assertRaises(TypeError):
            Incomplete()
        sender = OutboxSender()
        returned = sender.send_email("jsmith@example.com", JOHN_MESSAGE)
        self.check("OutboxSender: one call", "send_email('jsmith@example.com', JOHN_MESSAGE)",
                   (None, [("jsmith@example.com", JOHN_MESSAGE)]), (returned, sender.outbox))


class WorkedExampleTests(EmailSenderTest):
    """Input -> intermediate states -> final result, for both fixtures."""

    def run_fixture(self, name, fixture):
        trace, outbox = traced_run(fixture["file"])
        TRACES[name] = trace
        self.check(name + ": state 1, rows after the header is skipped", fixture["file"],
                   fixture["rows"], trace[0][2])
        self.check(name + ": messages built and sent, in order", fixture["file"],
                   fixture["trace"], trace)
        self.check(name + ": final result, what the EmailSender received", fixture["file"],
                   fixture["outbox"], outbox)

    def test_smallest_input_one_person(self):
        self.run_fixture("smallest", SMALLEST)

    def test_ordinary_input_three_people(self):
        self.run_fixture("ordinary", ORDINARY)

    def test_the_message_text_is_exactly_as_written_by_hand(self):
        self.check("create_message('John')", "John", JOHN_MESSAGE,
                   bm.BirthdayMessage.create_message("John"))


class ExistingBehaviourTests(EmailSenderTest):
    """Behaviour around EmailSender that the documentation must not change."""

    def test_the_real_sender_logs_in_and_sends_through_gmail(self):
        FakeSMTP_SSL.calls = []
        with mock.patch("smtplib.SMTP_SSL", FakeSMTP_SSL):
            sender = bm.GmailEmailSender(GMAIL["sender"], GMAIL["password"])
            sender.send_email("jsmith@example.com", JOHN_MESSAGE)
        self.check("GmailEmailSender.send_email: calls on the fake SMTP_SSL",
                   "send_email('jsmith@example.com', JOHN_MESSAGE)", GMAIL_CALLS,
                   FakeSMTP_SSL.calls)

    def test_the_shipped_birthday_csv_sends_no_email(self):
        # The shipped file has one line and no header, so that line (John) is skipped.
        with tempfile.TemporaryDirectory() as folder:
            path = shutil.copy(SHIPPED_CSV, folder)
            rows = bm.BirthdayListManager(path).load_birthdays()
            sender = OutboxSender()
            bm.BirthdayNotifier(sender, bm.BirthdayListManager(path)).notify_birthdays()
        with open(SHIPPED_CSV, "rb") as f:
            shipped = f.read()
        self.check("shipped birthday.csv: its bytes", "birthday.csv",
                   b"John,Smith,jsmith@example.com,01011990\n", shipped)
        self.check("shipped birthday.csv: rows loaded and emails sent", "birthday.csv",
                   ([], []), (rows, sender.outbox))

    def test_a_removed_person_gets_no_email(self):
        # remove_birthday (L50-60) rebuilds the rows in updated_lines and rewrites the
        # file with csv.writer, which ends each row with \r\n.
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "birthday.csv")
            with open(path, "w", newline="") as f:
                f.write(ORDINARY["file"])
            bm.BirthdayListManager(path).remove_birthday("Ravi")
            with open(path, "rb") as f:
                rewritten = f.read()
            sender = OutboxSender()
            bm.BirthdayNotifier(sender, bm.BirthdayListManager(path)).notify_birthdays()
        self.check("remove_birthday('Ravi'): file afterwards", "ordinary file",
                   b"first_name,last_name,email,dob\r\n"
                   b"Ann,Lee,ann@example.com,02031995\r\n"
                   b"Meera,Iyer,meera@example.com,30121988\r\n", rewritten)
        self.check("remove_birthday('Ravi') then notify: recipients", "ordinary file",
                   ["ann@example.com", "meera@example.com"],
                   [recipient for recipient, _ in sender.outbox])


class DocumentationTests(EmailSenderTest):
    """The worked example in EmailSender's docstring is run, and what it shows is checked."""

    def run_docstring(self):
        finder = doctest.DocTestFinder(recurse=False)
        tests = finder.find(bm.EmailSender, "EmailSender", module=bm,
                            globs=dict(vars(bm)))
        examples = [example for test in tests for example in test.examples]
        log = []
        runner = doctest.DocTestRunner(verbose=False)
        old_cwd = os.getcwd()
        with tempfile.TemporaryDirectory() as folder:
            os.chdir(folder)
            try:
                for test in tests:
                    runner.run(test, out=log.append)
            finally:
                os.chdir(old_cwd)
            left_behind = sorted(os.listdir(folder))
        DOCTEST.update(examples=len(examples), failed=runner.failures, tried=runner.tries,
                       left_behind=left_behind, log="".join(log),
                       shown=[example.want for example in examples])
        return DOCTEST

    def test_the_docstring_example_runs_and_shows_its_real_output(self):
        result = self.run_docstring()
        self.check("docstring example: examples found (at least 1)", "EmailSender.__doc__",
                   True, result["examples"] >= 1)
        self.check("docstring example: shown output that differs from the real output",
                   "EmailSender.__doc__", 0, result["failed"])
        self.check("docstring example: files left in the working folder",
                   "EmailSender.__doc__", [], result["left_behind"])

    def test_the_docstring_shows_the_hand_calculated_results(self):
        shown = "".join(self.run_docstring()["shown"])
        expected = [repr(SMALLEST["rows"]) + "\n",
                    repr(SMALLEST["outbox"]) + "\n",
                    repr([recipient for recipient, _ in ORDINARY["outbox"]]) + "\n"]
        self.check("docstring shows the smallest rows, outbox and ordinary recipients",
                   "EmailSender.__doc__", [True, True, True],
                   [text in shown for text in expected])


if __name__ == "__main__":
    unittest.main(verbosity=2)
