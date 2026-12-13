# R35-T007 evidence: EmailSender worked example

- Run: baseline, before Birthday-Manager.py was edited
- Command: `python3 work/R35-T007/check.py --baseline`
- Date (UTC): 2026-12-13 11:46:29
- Tests run: 12, passed: 10, failures: 2, errors: 0 -> **FAIL**

## Tool versions

| tool | version |
|---|---|
| python | 3.13.18 |
| platform | Linux-6.18.44-fc-v1607-x86_64-with-glibc2.39 |
| unittest, doctest | standard library of this Python |
| third-party packages | none needed |

## Preconditions and the source lines that set each one up

| precondition | source line(s) | code |
|---|---|---|
| EmailSender is an abstract class | Birthday-Manager.py:L7 | `class EmailSender(ABC):` |
| send_email(recipient, message) must be defined by a subclass | Birthday-Manager.py:L8 | `@abstractmethod` |
| row 1 of the birthday file is always skipped as the header | Birthday-Manager.py:L42 | `next(reader)` |
| each row is unpacked into exactly 4 values | Birthday-Manager.py:L70 | `for fname, lname, email, dob in birthdays:` |
| the message is built from column 1 (first name) | Birthday-Manager.py:L71 | `message = BirthdayMessage.create_message(fname)` |
| send_email gets column 3 (email) and the message, once per row | Birthday-Manager.py:L72 | `self.email_sender.send_email(email, message)` |
| the real sender connects to smtp.gmail.com:465 (faked here) | Birthday-Manager.py:L20 | `with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as server:` |
| remove_birthday rebuilds the file from an empty list | Birthday-Manager.py:L51 | `updated_lines = []` |

## Inputs (fixtures)

- **smallest**: birthday file `'first_name,last_name,email,dob\nJohn,Smith,jsmith@example.com,01011990\n'`
- **ordinary**: birthday file `'first_name,last_name,email,dob\nAnn,Lee,ann@example.com,02031995\nRavi,Kumar,ravi@example.com,15081990\nMeera,Iyer,meera@example.com,30121988\n'`
- every file is written to a fresh temporary folder; the sender is `OutboxSender`, which keeps each email in a list

## Trace, smallest input: worked out by hand vs recorded

| # | worked out by hand (before editing) | recorded | match |
|---|---|---|---|
| 1 | `load_birthdays() -> [['John', 'Smith', 'jsmith@example.com', '01011990']]` | `load_birthdays() -> [['John', 'Smith', 'jsmith@example.com', '01011990']]` | yes |
| 2 | `create_message('John') -> 'Hi John, ...'` | `create_message('John') -> 'Hi John, ...'` | yes |
| 3 | `send_email('jsmith@example.com', 'Hi John, ...') -> None` | `send_email('jsmith@example.com', 'Hi John, ...') -> None` | yes |

Final result (what the EmailSender received): `[('jsmith@example.com', 'Hi John,\n\nI wish you a very Happy Birthday.\n\nI hope you had a great day.')]`

## Trace, ordinary input: worked out by hand vs recorded

| # | worked out by hand (before editing) | recorded | match |
|---|---|---|---|
| 1 | `load_birthdays() -> [['Ann', 'Lee', 'ann@example.com', '02031995'], ['Ravi', 'Kumar', 'ravi@example.com', '15081990'], ['Meera', 'Iyer', 'meera@example.com', '30121988']]` | `load_birthdays() -> [['Ann', 'Lee', 'ann@example.com', '02031995'], ['Ravi', 'Kumar', 'ravi@example.com', '15081990'], ['Meera', 'Iyer', 'meera@example.com', '30121988']]` | yes |
| 2 | `create_message('Ann') -> 'Hi Ann, ...'` | `create_message('Ann') -> 'Hi Ann, ...'` | yes |
| 3 | `send_email('ann@example.com', 'Hi Ann, ...') -> None` | `send_email('ann@example.com', 'Hi Ann, ...') -> None` | yes |
| 4 | `create_message('Ravi') -> 'Hi Ravi, ...'` | `create_message('Ravi') -> 'Hi Ravi, ...'` | yes |
| 5 | `send_email('ravi@example.com', 'Hi Ravi, ...') -> None` | `send_email('ravi@example.com', 'Hi Ravi, ...') -> None` | yes |
| 6 | `create_message('Meera') -> 'Hi Meera, ...'` | `create_message('Meera') -> 'Hi Meera, ...'` | yes |
| 7 | `send_email('meera@example.com', 'Hi Meera, ...') -> None` | `send_email('meera@example.com', 'Hi Meera, ...') -> None` | yes |

Final result (what the EmailSender received): `[('ann@example.com', 'Hi Ann,\n\nI wish you a very Happy Birthday.\n\nI hope you had a great day.'), ('ravi@example.com', 'Hi Ravi,\n\nI wish you a very Happy Birthday.\n\nI hope you had a great day.'), ('meera@example.com', 'Hi Meera,\n\nI wish you a very Happy Birthday.\n\nI hope you had a great day.')]`

## Docstring example (EmailSender.__doc__, run with doctest)

- examples found: 0, run: 0, shown output different from real output: 0
- files left in the working folder: `[]`

## Expected vs actual

| check | input | expected | actual | result |
|---|---|---|---|---|
| docstring example: examples found (at least 1) | `EmailSender.__doc__` | `True` | `False` | FAIL |
| docstring shows the smallest rows, outbox and ordinary recipients | `EmailSender.__doc__` | `[True, True, True]` | `[False, False, False]` | FAIL |
| remove_birthday('Ravi'): file afterwards | `ordinary file` | `b'first_name,last_name,email,dob\r\nAnn,Lee,ann@example.com,02031995\r\nMeera,Iyer,meera@example.com,30121988\r\n'` | `b'first_name,last_name,email,dob\r\nAnn,Lee,ann@example.com,02031995\r\nMeera,Iyer,meera@example.com,30121988\r\n'` | PASS |
| remove_birthday('Ravi') then notify: recipients | `ordinary file` | `['ann@example.com', 'meera@example.com']` | `['ann@example.com', 'meera@example.com']` | PASS |
| GmailEmailSender.send_email: calls on the fake SMTP_SSL | `send_email('jsmith@example.com', JOHN_MESSAGE)` | `[('SMTP_SSL', 'smtp.gmail.com', 465, 'an ssl.SSLContext'), ('login', 'you@example.com', 'examplePassword'), ('sendmail', 'you@example.com', 'jsmith@example.com', 'Hi John,\n\nI wish you a very Happy Birthday.\n\nI hope you had a great day.'), ('close',)]` | `[('SMTP_SSL', 'smtp.gmail.com', 465, 'an ssl.SSLContext'), ('login', 'you@example.com', 'examplePassword'), ('sendmail', 'you@example.com', 'jsmith@example.com', 'Hi John,\n\nI wish you a very Happy Birthday.\n\nI hope you had a great day.'), ('close',)]` | PASS |
| shipped birthday.csv: its bytes | `birthday.csv` | `b'John,Smith,jsmith@example.com,01011990\n'` | `b'John,Smith,jsmith@example.com,01011990\n'` | PASS |
| shipped birthday.csv: rows loaded and emails sent | `birthday.csv` | `([], [])` | `([], [])` | PASS |
| OutboxSender: one call | `send_email('jsmith@example.com', JOHN_MESSAGE)` | `(None, [('jsmith@example.com', 'Hi John,\n\nI wish you a very Happy Birthday.\n\nI hope you had a great day.')])` | `(None, [('jsmith@example.com', 'Hi John,\n\nI wish you a very Happy Birthday.\n\nI hope you had a great day.')])` | PASS |
| EmailSender() raises | `EmailSender()` | `TypeError` | `TypeError` | PASS |
| abstract methods | `EmailSender` | `['send_email']` | `['send_email']` | PASS |
| send_email parameters | `EmailSender.send_email` | `['self', 'recipient', 'message']` | `['self', 'recipient', 'message']` | PASS |
| precondition: EmailSender is an abstract class | `class EmailSender(ABC):` | `1` | `1` | PASS |
| precondition: send_email(recipient, message) must be defined by a subclass | `@abstractmethod` | `1` | `1` | PASS |
| precondition: row 1 of the birthday file is always skipped as the header | `next(reader)` | `1` | `1` | PASS |
| precondition: each row is unpacked into exactly 4 values | `for fname, lname, email, dob in birthdays:` | `1` | `1` | PASS |
| precondition: the message is built from column 1 (first name) | `message = BirthdayMessage.create_message(fname)` | `1` | `1` | PASS |
| precondition: send_email gets column 3 (email) and the message, once per row | `self.email_sender.send_email(email, message)` | `1` | `1` | PASS |
| precondition: the real sender connects to smtp.gmail.com:465 (faked here) | `with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as server:` | `1` | `1` | PASS |
| precondition: remove_birthday rebuilds the file from an empty list | `updated_lines = []` | `1` | `1` | PASS |
| ordinary: state 1, rows after the header is skipped | `'first_name,last_name,email,dob\nAnn,Lee,ann@example.com,02031995\nRavi,Kumar,ravi@example.com,15081990\nMeera,Iyer,meera@example.com,30121988\n'` | `[['Ann', 'Lee', 'ann@example.com', '02031995'], ['Ravi', 'Kumar', 'ravi@example.com', '15081990'], ['Meera', 'Iyer', 'meera@example.com', '30121988']]` | `[['Ann', 'Lee', 'ann@example.com', '02031995'], ['Ravi', 'Kumar', 'ravi@example.com', '15081990'], ['Meera', 'Iyer', 'meera@example.com', '30121988']]` | PASS |
| ordinary: messages built and sent, in order | `'first_name,last_name,email,dob\nAnn,Lee,ann@example.com,02031995\nRavi,Kumar,ravi@example.com,15081990\nMeera,Iyer,meera@example.com,30121988\n'` | `7 steps (table above)` | `7 steps (table above)` | PASS |
| ordinary: final result, what the EmailSender received | `'first_name,last_name,email,dob\nAnn,Lee,ann@example.com,02031995\nRavi,Kumar,ravi@example.com,15081990\nMeera,Iyer,meera@example.com,30121988\n'` | `[('ann@example.com', 'Hi Ann,\n\nI wish you a very Happy Birthday.\n\nI hope you had a great day.'), ('ravi@example.com', 'Hi Ravi,\n\nI wish you a very Happy Birthday.\n\nI hope you had a great day.'), ('meera@example.com', 'Hi Meera,\n\nI wish you a very Happy Birthday.\n\nI hope you had a great day.')]` | `[('ann@example.com', 'Hi Ann,\n\nI wish you a very Happy Birthday.\n\nI hope you had a great day.'), ('ravi@example.com', 'Hi Ravi,\n\nI wish you a very Happy Birthday.\n\nI hope you had a great day.'), ('meera@example.com', 'Hi Meera,\n\nI wish you a very Happy Birthday.\n\nI hope you had a great day.')]` | PASS |
| smallest: state 1, rows after the header is skipped | `'first_name,last_name,email,dob\nJohn,Smith,jsmith@example.com,01011990\n'` | `[['John', 'Smith', 'jsmith@example.com', '01011990']]` | `[['John', 'Smith', 'jsmith@example.com', '01011990']]` | PASS |
| smallest: messages built and sent, in order | `'first_name,last_name,email,dob\nJohn,Smith,jsmith@example.com,01011990\n'` | `3 steps (table above)` | `3 steps (table above)` | PASS |
| smallest: final result, what the EmailSender received | `'first_name,last_name,email,dob\nJohn,Smith,jsmith@example.com,01011990\n'` | `[('jsmith@example.com', 'Hi John,\n\nI wish you a very Happy Birthday.\n\nI hope you had a great day.')]` | `[('jsmith@example.com', 'Hi John,\n\nI wish you a very Happy Birthday.\n\nI hope you had a great day.')]` | PASS |
| create_message('John') | `John` | `'Hi John,\n\nI wish you a very Happy Birthday.\n\nI hope you had a great day.'` | `'Hi John,\n\nI wish you a very Happy Birthday.\n\nI hope you had a great day.'` | PASS |

## unittest output

```
test_the_docstring_example_runs_and_shows_its_real_output (BirthdayManagerTest.DocumentationTests.test_the_docstring_example_runs_and_shows_its_real_output) ... FAIL
test_the_docstring_shows_the_hand_calculated_results (BirthdayManagerTest.DocumentationTests.test_the_docstring_shows_the_hand_calculated_results) ... FAIL
test_a_removed_person_gets_no_email (BirthdayManagerTest.ExistingBehaviourTests.test_a_removed_person_gets_no_email) ... ok
test_the_real_sender_logs_in_and_sends_through_gmail (BirthdayManagerTest.ExistingBehaviourTests.test_the_real_sender_logs_in_and_sends_through_gmail) ... ok
test_the_shipped_birthday_csv_sends_no_email (BirthdayManagerTest.ExistingBehaviourTests.test_the_shipped_birthday_csv_sends_no_email) ... ok
test_a_subclass_that_defines_send_email_works (BirthdayManagerTest.InterfaceTests.test_a_subclass_that_defines_send_email_works) ... ok
test_email_sender_cannot_be_created_directly (BirthdayManagerTest.InterfaceTests.test_email_sender_cannot_be_created_directly) ... ok
test_the_only_method_to_define_is_send_email_recipient_message (BirthdayManagerTest.InterfaceTests.test_the_only_method_to_define_is_send_email_recipient_message) ... ok
test_each_precondition_is_set_up_by_a_source_line (BirthdayManagerTest.PreconditionTests.test_each_precondition_is_set_up_by_a_source_line) ... ok
test_ordinary_input_three_people (BirthdayManagerTest.WorkedExampleTests.test_ordinary_input_three_people) ... ok
test_smallest_input_one_person (BirthdayManagerTest.WorkedExampleTests.test_smallest_input_one_person) ... ok
test_the_message_text_is_exactly_as_written_by_hand (BirthdayManagerTest.WorkedExampleTests.test_the_message_text_is_exactly_as_written_by_hand) ... ok

======================================================================
FAIL: test_the_docstring_example_runs_and_shows_its_real_output (BirthdayManagerTest.DocumentationTests.test_the_docstring_example_runs_and_shows_its_real_output)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/home/user/python-scripts/Automating Emails/BirthdayManagerTest.py", line 367, in test_the_docstring_example_runs_and_shows_its_real_output
    self.check("docstring example: examples found (at least 1)", "EmailSender.__doc__",
    ~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
               True, result["examples"] >= 1)
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/home/user/python-scripts/Automating Emails/BirthdayManagerTest.py", line 227, in check
    self.assertEqual(expected, actual,
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^
                     "%s: expected %r, actual %r" % (name, expected, actual))
                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: True != False : docstring example: examples found (at least 1): expected True, actual False

======================================================================
FAIL: test_the_docstring_shows_the_hand_calculated_results (BirthdayManagerTest.DocumentationTests.test_the_docstring_shows_the_hand_calculated_results)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/home/user/python-scripts/Automating Emails/BirthdayManagerTest.py", line 379, in test_the_docstring_shows_the_hand_calculated_results
    self.check("docstring shows the smallest rows, outbox and ordinary recipients",
    ~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
               "EmailSender.__doc__", [True, True, True],
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
               [text in shown for text in expected])
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/home/user/python-scripts/Automating Emails/BirthdayManagerTest.py", line 227, in check
    self.assertEqual(expected, actual,
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^
                     "%s: expected %r, actual %r" % (name, expected, actual))
                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Lists differ: [True, True, True] != [False, False, False]

First differing element 0:
True
False

- [True, True, True]
+ [False, False, False] : docstring shows the smallest rows, outbox and ordinary recipients: expected [True, True, True], actual [False, False, False]

----------------------------------------------------------------------
Ran 12 tests in 0.012s

FAILED (failures=2)
```
