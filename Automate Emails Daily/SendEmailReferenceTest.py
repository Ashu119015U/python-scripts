"""Reference-comparison tests for send_email in Automate Emails Daily/main.py (task R35-T003).

Run them with:  python3 work/R35-T003/check.py   (from the repository root)

send_email() talks to Gmail's SMTP server. The tests never touch the network:
smtplib.SMTP is replaced by a fake server that records every call and keeps
each sent message instead of sending it. Attachment files are real files made
inside a fresh temporary folder, so the file system is controlled too.

Each sent message is read back with Python's email parser and turned into a
short summary (headers, body, attachments). That summary is compared with a
small independent REFERENCE (an "oracle") that predicts the same summary from
simple written rules. The reference never calls send_email and does not build
emails with the email library; it uses its own file-type table.

main.py calls send_email once at import time (its "Example usage" block), so it
is imported with the fake server in place too.

All inputs and expected values below were written by hand from reading the
source and its README, before the source was run or edited.
"""
import email
import email.policy
import importlib.util
import io
import os
import smtplib
import ssl
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(HERE, "main.py")

# Every check appends {check, input, expected, actual, result} here.
# work/R35-T003/check.py writes this list into the evidence file.
REPORT = []
# Precondition -> (file, [line numbers], code), filled by PreconditionTests.
SOURCE_LINES = {}

STARS = "*" * 38   # the separator line main.py prints

# Attachment files the tests create (name -> exact bytes).
FILES = {
    "notes.txt": b"hello notes\n",
    "report.pdf": b"%PDF-1.4 tiny test file\n",
    "photo.jpg": b"\xff\xd8\xff\xe0 tiny test jpeg",
    "data.bin123": b"\x00\x01\x02\x03",
    "path/to/attachment1.pdf": b"%PDF-1.4 attachment one\n",
    "path/to/attachment2.jpg": b"\xff\xd8\xff\xe0 attachment two",
}
# "missing.pdf" is deliberately never created.

# Each precondition the tests rely on: (description, file, exact code, how many lines).
PRECONDITIONS = [
    ("send_email is the function under test",
     "main.py", "def send_email(sender_email: str,", 1),
    ('the subject defaults to "No subject"',
     "main.py", 'email_subject: str = "No subject",', 1),
    ('From is "name <address>"',
     "main.py", 'msg["From"] = formataddr((f"{sender_name}", f"{sender_email}"))', 1),
    ("the sender is put in a Bcc header",
     "main.py", 'msg["BCC"] = sender_email', 1),
    ("is_html=True sends the body as text/html",
     "main.py", "msg.add_alternative(email_body, subtype='html')", 1),
    ("is_html=False sends the body as text/plain",
     "main.py", "msg.set_content(email_body)", 1),
    ("an attachment's type is guessed from its file name",
     "main.py", "mime_type, _ = guess_type(file_path)", 1),
    ("an unknown file type is sent as application/octet-stream",
     "main.py", "mime_main, mime_subtype = 'application', 'octet-stream'", 1),
    ("an unreadable attachment is skipped with a printed message",
     "main.py", 'print(f"Failed to attach {file_path}: {e}")', 1),
    ("the server is smtp.gmail.com port 587",
     "main.py", "smtp_port = 587", 1),
    ("the server is smtp.gmail.com port 587 (host)",
     "main.py", 'smtp_server = "smtp.gmail.com"', 1),
    ("login happens once, with the sender address and password",
     "main.py", "my_server.login(sender_email, password)", 1),
    ("one copy per receiver, in list order",
     "main.py", "for receiver in receiver_emails:", 1),
    ("each copy is sent to exactly one receiver",
     "main.py", "my_server.sendmail(sender_email, receiver, msg.as_string())", 1),
    ("To is removed after each copy, so each copy has one To",
     "main.py", 'del msg["To"]', 1),
    ("errors are printed, not raised (README: Error Handling)",
     "main.py", 'print(f"ERROR: {e}")', 1),
    ("fixture anchor: the example receivers",
     "main.py", 'receiver_emails = ["receiver1-email@gmail.com", "receiver2-email@gmail.com"]', 1),
    ("fixture anchor: the example attachments",
     "main.py", 'attachments = ["path/to/attachment1.pdf", "path/to/attachment2.jpg"]', 1),
]


# ---------------------------------------------------------------------------
# Controlled external state: a fake SMTP server and a temporary folder
# ---------------------------------------------------------------------------
class FakeServer:
    """Stands in for an smtplib.SMTP connection. Records calls, sends nothing."""

    def __init__(self, calls, sent, login_error):
        self.calls, self.sent, self.login_error = calls, sent, login_error

    def starttls(self, context=None):
        self.calls.append(("starttls", isinstance(context, ssl.SSLContext)))

    def login(self, user, password):
        self.calls.append(("login", user, password))
        if self.login_error is not None:
            raise self.login_error

    def sendmail(self, from_addr, to_addr, message):
        self.calls.append(("sendmail", from_addr, to_addr))
        self.sent.append(message)

    def quit(self):
        self.calls.append(("quit",))


def fake_smtp(calls, sent, connect_error=None, login_error=None):
    """Returns a replacement for smtplib.SMTP(host, port)."""
    def connect(host, port):
        calls.append(("connect", host, port))
        if connect_error is not None:
            raise connect_error
        return FakeServer(calls, sent, login_error)
    return connect


class InFolder:
    """Run code inside a fresh temporary folder that holds the FILES."""

    def __enter__(self):
        self.old = os.getcwd()
        self.tmp = tempfile.TemporaryDirectory()
        for name, data in FILES.items():
            path = os.path.join(self.tmp.name, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(data)
        os.chdir(self.tmp.name)
        return self

    def __exit__(self, *exc):
        os.chdir(self.old)
        self.tmp.cleanup()


def load_main():
    """Import main.py with the fake server in place (it sends an example at import)."""
    calls, sent, printed = [], [], io.StringIO()
    spec = importlib.util.spec_from_file_location("automate_emails_daily_main", MAIN)
    module = importlib.util.module_from_spec(spec)
    with tempfile.TemporaryDirectory() as empty, mock.patch("smtplib.SMTP", fake_smtp(calls, sent)):
        old = os.getcwd()
        os.chdir(empty)            # the example's attachment paths do not exist here
        try:
            with redirect_stdout(printed):
                spec.loader.exec_module(module)
        finally:
            os.chdir(old)
    return module, calls, sent, printed.getvalue()


MAIN_MODULE, IMPORT_CALLS, IMPORT_SENT, IMPORT_PRINTED = load_main()


def summarize(message_text):
    """Read one sent message back and keep only what the contract talks about."""
    m = email.message_from_string(message_text, policy=email.policy.default)
    body, attachments = None, []
    for part in m.walk():
        if part.get_content_maintype() == "multipart":
            continue
        if part.is_attachment():
            attachments.append((part.get_filename(), part.get_content_type(),
                                part.get_payload(decode=True)))
        elif body is None:
            body = (part.get_content_type(), part.get_content())
    return {
        "Subject": m["Subject"], "From": m["From"], "To": m["To"], "Bcc": m["Bcc"],
        "shape": m.get_content_type(), "body": body, "attachments": attachments,
    }


def run_send_email(kwargs, connect_error=None, login_error=None):
    """Call send_email once with fresh copies of the inputs, inside InFolder."""
    calls, sent, printed = [], [], io.StringIO()
    fresh = {k: (list(v) if isinstance(v, list) else v) for k, v in kwargs.items()}
    with InFolder(), mock.patch.object(MAIN_MODULE.smtplib, "SMTP",
                                       fake_smtp(calls, sent, connect_error, login_error)):
        with redirect_stdout(printed):
            try:
                returned = MAIN_MODULE.send_email(**fresh)
                outcome = "returned %r" % (returned,)
            except Exception as error:   # recorded, so the evidence shows what happened
                outcome = "raised %s: %s" % (type(error).__name__, error)
    return {
        "outcome": outcome,
        "calls": calls,
        "messages": [summarize(text) for text in sent],
        "printed": printed.getvalue().splitlines(),
        "inputs unchanged": fresh == kwargs,
    }


# ---------------------------------------------------------------------------
# The independent reference (oracle). It does not call send_email.
# ---------------------------------------------------------------------------
# Hand-written file-type table (a different method from mimetypes.guess_type).
REFERENCE_TYPES = {".txt": "text/plain", ".pdf": "application/pdf", ".jpg": "image/jpeg"}


def reference(sender_email, sender_name, password, receiver_emails, email_body,
              email_subject="No subject", is_html=False, attachments=None):
    """Predict send_email's observable result from the written rules."""
    printed, attached = [], []
    for path in attachments or []:
        if path in FILES:
            name = path.split("/")[-1]
            kind = REFERENCE_TYPES.get(os.path.splitext(name)[1], "application/octet-stream")
            attached.append((name, kind, FILES[path]))
            printed.append("Attached file: " + name)
        else:
            printed.append("Failed to attach %s: [Errno 2] No such file or directory: '%s'"
                           % (path, path))
    printed += ["Connecting to Server...", "Connected to server!",
                "Sending email from: " + sender_email, STARS]
    calls = [("connect", "smtp.gmail.com", 587), ("starttls", True),
             ("login", sender_email, password)]
    messages = []
    for receiver in receiver_emails:
        calls.append(("sendmail", sender_email, receiver))
        printed += ["Sending email to: " + receiver, "...",
                    "Successfully sent to: " + receiver, STARS]
        if attached:
            shape = "multipart/mixed"
        elif is_html:
            shape = "multipart/alternative"
        else:
            shape = "text/plain"
        body_text = email_body if email_body.endswith("\n") else email_body + "\n"
        messages.append({
            "Subject": email_subject,
            "From": "%s <%s>" % (sender_name, sender_email),
            "To": receiver,
            "Bcc": sender_email,
            "shape": shape,
            "body": ("text/html" if is_html else "text/plain", body_text),
            "attachments": attached,
        })
    calls.append(("quit",))
    return {"outcome": "returned None", "calls": calls, "messages": messages,
            "printed": printed, "inputs unchanged": True}


# 24 small valid inputs: 3 receiver lists x 2 formats x 4 attachment lists.
RECEIVER_LISTS = [[], ["ann@example.com"], ["ann@example.com", "bob@example.com"]]
FORMATS = [False, True]
ATTACHMENT_LISTS = [None, ["notes.txt"], ["report.pdf", "photo.jpg"],
                    ["missing.pdf", "data.bin123"]]


def domain():
    cases = []
    for receivers in RECEIVER_LISTS:
        for is_html in FORMATS:
            for attachments in ATTACHMENT_LISTS:
                case = {
                    "sender_email": "me@example.com",
                    "sender_name": "Me Sender",
                    "password": "app-password",
                    "receiver_emails": receivers,
                    "email_body": "<p>Hello</p>" if is_html else "Hello",
                    "is_html": is_html,
                    "attachments": attachments,
                }
                if len(cases) % 2 == 1:      # every other case sets a subject
                    case["email_subject"] = "Weekly update"
                cases.append(case)
    return cases


CASES = domain()

# ---------------------------------------------------------------------------
# Fixtures with literal expected values (written out in full, not via the oracle)
# ---------------------------------------------------------------------------
SMALLEST = {"sender_email": "me@example.com", "sender_name": "Me", "password": "pw",
            "receiver_emails": ["ann@example.com"], "email_body": ""}
SMALLEST_EXPECTED = {
    "outcome": "returned None",
    "calls": [("connect", "smtp.gmail.com", 587), ("starttls", True), ("login", "me@example.com", "pw"),
              ("sendmail", "me@example.com", "ann@example.com"), ("quit",)],
    "messages": [{"Subject": "No subject", "From": "Me <me@example.com>", "To": "ann@example.com",
                  "Bcc": "me@example.com", "shape": "text/plain", "body": ("text/plain", "\n"),
                  "attachments": []}],
    "printed": ["Connecting to Server...", "Connected to server!", "Sending email from: me@example.com",
                STARS, "Sending email to: ann@example.com", "...",
                "Successfully sent to: ann@example.com", STARS],
    "inputs unchanged": True,
}

# Ordinary input: the "Example usage" values at the bottom of main.py, with the
# two attachment files present in the temporary folder.
EXAMPLE_BODY = """
<h1>Good Morning!</h1>
<p>Hope you have a <strong>wonderful day</strong>.</p>
"""
ORDINARY = {"sender_email": "your-email@gmail.com", "sender_name": "your name",
            "password": "app-password",
            "receiver_emails": ["receiver1-email@gmail.com", "receiver2-email@gmail.com"],
            "email_body": EXAMPLE_BODY, "email_subject": "Good morning", "is_html": True,
            "attachments": ["path/to/attachment1.pdf", "path/to/attachment2.jpg"]}
ORDINARY_COPY = {"Subject": "Good morning", "From": "your name <your-email@gmail.com>",
                 "Bcc": "your-email@gmail.com", "shape": "multipart/mixed",
                 "body": ("text/html", EXAMPLE_BODY),
                 "attachments": [("attachment1.pdf", "application/pdf", b"%PDF-1.4 attachment one\n"),
                                 ("attachment2.jpg", "image/jpeg", b"\xff\xd8\xff\xe0 attachment two")]}
ORDINARY_EXPECTED = {
    "outcome": "returned None",
    "calls": [("connect", "smtp.gmail.com", 587), ("starttls", True),
              ("login", "your-email@gmail.com", "app-password"),
              ("sendmail", "your-email@gmail.com", "receiver1-email@gmail.com"),
              ("sendmail", "your-email@gmail.com", "receiver2-email@gmail.com"), ("quit",)],
    "messages": [dict(ORDINARY_COPY, To="receiver1-email@gmail.com"),
                 dict(ORDINARY_COPY, To="receiver2-email@gmail.com")],
    "printed": ["Attached file: attachment1.pdf", "Attached file: attachment2.jpg",
                "Connecting to Server...", "Connected to server!",
                "Sending email from: your-email@gmail.com", STARS,
                "Sending email to: receiver1-email@gmail.com", "...",
                "Successfully sent to: receiver1-email@gmail.com", STARS,
                "Sending email to: receiver2-email@gmail.com", "...",
                "Successfully sent to: receiver2-email@gmail.com", STARS],
    "inputs unchanged": True,
}


class ReferenceTest(unittest.TestCase):
    def check(self, name, given, expected, actual):
        """Record expected vs actual for the evidence file, then assert."""
        REPORT.append({
            "check": name,
            "input": given,
            "expected": expected,
            "actual": actual,
            "result": "PASS" if expected == actual else "FAIL",
        })
        self.assertEqual(expected, actual,
                         "%s: expected %r, actual %r" % (name, expected, actual))


class PreconditionTests(ReferenceTest):
    """Each precondition is named together with the source line(s) that set it up."""

    def test_each_precondition_is_set_up_by_its_source_lines(self):
        for description, filename, code, expected_count in PRECONDITIONS:
            with open(os.path.join(HERE, filename)) as f:
                lines = f.read().splitlines()
            with self.subTest(precondition=description):
                # Compare code only: ignore indentation and any trailing # comment.
                found = [n for n, line in enumerate(lines, start=1)
                         if line.split("  #")[0].strip() == code]
                where = ", ".join("%s:L%d" % (filename, n) for n in found) or "not found"
                SOURCE_LINES[description] = (filename, found, code)
                self.check("precondition: %s (%s), lines found" % (description, where),
                           code, expected_count, len(found))


class FixtureTests(ReferenceTest):
    """Smallest and ordinary input, with every expected value written out in full."""

    def test_smallest_input(self):
        actual = run_send_email(SMALLEST)
        for key in SMALLEST_EXPECTED:
            self.check("smallest input: " + key, SMALLEST, SMALLEST_EXPECTED[key], actual[key])

    def test_ordinary_input_the_source_example(self):
        actual = run_send_email(ORDINARY)
        for key in ORDINARY_EXPECTED:
            self.check("ordinary input (source example): " + key, "main.py example usage",
                       ORDINARY_EXPECTED[key], actual[key])

    def test_import_runs_the_source_example_against_the_fake_server(self):
        # At import, main.py's example call runs with its own values. The two
        # attachment paths do not exist in the empty folder, and EMAIL_PASSWORD
        # is not needed by the fake server.
        self.check("import-time example: sendmail calls", "main.py example usage",
                   [("sendmail", "your-email@gmail.com", "receiver1-email@gmail.com"),
                    ("sendmail", "your-email@gmail.com", "receiver2-email@gmail.com")],
                   [c for c in IMPORT_CALLS if c[0] == "sendmail"])
        self.check("import-time example: first two printed lines", "main.py example usage",
                   ["Failed to attach path/to/attachment1.pdf: [Errno 2] No such file or "
                    "directory: 'path/to/attachment1.pdf'",
                    "Failed to attach path/to/attachment2.jpg: [Errno 2] No such file or "
                    "directory: 'path/to/attachment2.jpg'"],
                   IMPORT_PRINTED.splitlines()[:2])


class ReferenceComparisonTests(ReferenceTest):
    """send_email vs the independent reference on 24 small valid inputs."""

    def test_24_inputs_match_the_reference(self):
        self.assertGreaterEqual(len(CASES), 20)
        for number, case in enumerate(CASES, start=1):
            with self.subTest(case=number):
                expected = reference(**case)      # the oracle: does not call send_email
                actual = run_send_email(case)
                self.check("case %02d vs reference" % number, case, expected, actual)


class ErrorHandlingTests(ReferenceTest):
    """README: errors in connecting or sending are printed as "ERROR: ...", not raised."""

    def test_login_failure_is_printed_and_the_connection_closed(self):
        error = smtplib.SMTPAuthenticationError(535, b"Username and Password not accepted")
        actual = run_send_email(SMALLEST, login_error=error)
        self.check("login refused: outcome", SMALLEST, "returned None", actual["outcome"])
        self.check("login refused: calls", SMALLEST,
                   [("connect", "smtp.gmail.com", 587), ("starttls", True),
                    ("login", "me@example.com", "pw"), ("quit",)], actual["calls"])
        self.check("login refused: printed", SMALLEST,
                   ["Connecting to Server...",
                    "ERROR: (535, b'Username and Password not accepted')"], actual["printed"])

    def test_connection_failure_is_printed_not_raised(self):
        # Minimal reproducible case: the server cannot be reached at all.
        error = OSError("Network is unreachable")
        actual = run_send_email(SMALLEST, connect_error=error)
        self.check("server unreachable: printed", SMALLEST,
                   ["Connecting to Server...", "ERROR: Network is unreachable"], actual["printed"])
        self.check("server unreachable: calls", SMALLEST,
                   [("connect", "smtp.gmail.com", 587)], actual["calls"])
        self.check("server unreachable: outcome", SMALLEST, "returned None", actual["outcome"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
