import ssl
import smtplib
import csv
from abc import ABC, abstractmethod


class EmailSender(ABC):
    r"""Anything that can send one email: send_email(recipient, message).

    EmailSender only names the method; it cannot be created itself.
    GmailEmailSender (below) is the real one and sends through smtp.gmail.com.
    BirthdayNotifier works with any subclass that defines send_email.

    How a birthday file becomes emails:
      1. BirthdayListManager.load_birthdays() skips row 1 (the header) and
         returns the other rows: [first name, last name, email, date of birth].
      2. For each row, BirthdayMessage.create_message(first name) builds the text.
      3. Decisive step: email_sender.send_email(email, message), once per row,
         in file order. Only the email column and the message reach the sender;
         the last name and date of birth are never used.

    Example (run it with: python3 -m doctest -v Birthday-Manager.py). This
    sender keeps each email in a list, so no network or password is needed:

    >>> EmailSender()  # doctest: +ELLIPSIS
    Traceback (most recent call last):
    TypeError: Can't instantiate abstract class EmailSender...
    >>> class OutboxSender(EmailSender):
    ...     def __init__(self):
    ...         self.outbox = []
    ...     def send_email(self, recipient, message):
    ...         self.outbox.append((recipient, message))

    Input: a birthday file with a header row and one person.

    >>> import os, tempfile
    >>> folder = tempfile.TemporaryDirectory()
    >>> birthday_file = os.path.join(folder.name, "birthday.csv")
    >>> with open(birthday_file, "w") as f:
    ...     _ = f.write("first_name,last_name,email,dob\n"
    ...                 "John,Smith,jsmith@example.com,01011990\n")

    Intermediate state: the rows (header skipped) and the message for John.

    >>> manager = BirthdayListManager(birthday_file)
    >>> manager.load_birthdays()
    [['John', 'Smith', 'jsmith@example.com', '01011990']]
    >>> print(BirthdayMessage.create_message("John"))
    Hi John,
    <BLANKLINE>
    I wish you a very Happy Birthday.
    <BLANKLINE>
    I hope you had a great day.

    Result: the sender received one (recipient, message) pair.

    >>> sender = OutboxSender()
    >>> BirthdayNotifier(sender, manager).notify_birthdays()
    >>> sender.outbox
    [('jsmith@example.com', 'Hi John,\n\nI wish you a very Happy Birthday.\n\nI hope you had a great day.')]

    An ordinary file with three people gives three calls, in file order:

    >>> with open(birthday_file, "w") as f:
    ...     _ = f.write("first_name,last_name,email,dob\n"
    ...                 "Ann,Lee,ann@example.com,02031995\n"
    ...                 "Ravi,Kumar,ravi@example.com,15081990\n"
    ...                 "Meera,Iyer,meera@example.com,30121988\n")
    >>> sender = OutboxSender()
    >>> BirthdayNotifier(sender, manager).notify_birthdays()
    >>> [recipient for recipient, message in sender.outbox]
    ['ann@example.com', 'ravi@example.com', 'meera@example.com']
    >>> [message.splitlines()[0] for recipient, message in sender.outbox]
    ['Hi Ann,', 'Hi Ravi,', 'Hi Meera,']
    >>> folder.cleanup()

    Note: row 1 is always skipped, so a file must start with a header row. The
    shipped birthday.csv has no header, so its only person (John) gets no email.
    """

    @abstractmethod
    def send_email(self, recipient, message):
        pass


class GmailEmailSender(EmailSender):
    def __init__(self, sender_address, sender_password):
        self.sender_address = sender_address
        self.sender_password = sender_password

    def send_email(self, recipient, message):
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as server:
            server.login(self.sender_address, self.sender_password)
            server.sendmail(self.sender_address, recipient, message)


class BirthdayMessage:
    @staticmethod
    def create_message(fname):
        return f"""Hi {fname},

I wish you a very Happy Birthday.

I hope you had a great day."""


class BirthdayListManager:
    def __init__(self, filename):
        self.filename = filename

    def load_birthdays(self):
        with open(self.filename) as file:
            reader = csv.reader(file)
            next(reader)  # Skip header
            return list(reader)

    def add_birthday(self, new_data):
        with open(self.filename, "a", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(new_data)

    def remove_birthday(self, first_name):
        updated_lines = []
        with open(self.filename, "r") as file:
            reader = csv.reader(file)
            for row in reader:
                if row and row[0] != first_name:
                    updated_lines.append(row)

        with open(self.filename, "w", newline="") as file:
            writer = csv.writer(file)
            writer.writerows(updated_lines)


class BirthdayNotifier:
    def __init__(self, email_sender, birthday_list_manager):
        self.email_sender = email_sender
        self.birthday_list_manager = birthday_list_manager

    def notify_birthdays(self):
        birthdays = self.birthday_list_manager.load_birthdays()
        for fname, lname, email, dob in birthdays:
            message = BirthdayMessage.create_message(fname)
            self.email_sender.send_email(email, message)


def main():
    sender_address = "you@example.com"
    sender_password = "examplePassword"
    birthday_file = "birthday.csv"

    email_sender = GmailEmailSender(sender_address, sender_password)
    birthday_list_manager = BirthdayListManager(birthday_file)
    notifier = BirthdayNotifier(email_sender, birthday_list_manager)

    notifier.notify_birthdays()

    while True:
        choice = input(
            """Do you wish to add or remove names from the csv file?
            If you would like to add names type 'add'
            Otherwise if you would like to remove names type 'remove'
            When you are finished, type 'exit': """
        ).strip().lower()

        if choice == "exit":
            break
        elif choice == "add":
            new_data = input("Enter data as first name,lastname,email,date of birth: ")
            new_data = new_data.split(",")
            birthday_list_manager.add_birthday(new_data)
        elif choice == "remove":
            removal = input("Enter the first name of the person to be removed: ")
            birthday_list_manager.remove_birthday(removal)
        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    main()
