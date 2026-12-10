"""Boundary tests for Pizza Order/order.py (task R35-T002).

Run them with:  python3 work/R35-T002/check.py   (from the repository root)

order.py is an interactive script: it reads every answer with input() and
then hands the finished order (pizza_lst) to generateReceipt() from
pizzaReceipt.py. The only external input is the keyboard, so the tests
replace input() with a fake keyboard that types a fixed list of answers.

Most tests run order.py inside this process with runpy, so they can see:
  * the order list that reaches generateReceipt (the result),
  * every question the program asked (to count "asked again" cases),
  * everything it printed (including the receipt).
One test runs order.py as a separate program with a time limit, because the
original code freezes forever on that input (see ToppingBoundaryTests).

All inputs and expected values below were written by hand from reading the
source, before the source was run or edited.
"""
import io
import os
import runpy
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = os.path.join(HERE, "order.py")
RECEIPT = os.path.join(HERE, "pizzaReceipt.py")
if HERE not in sys.path:
    sys.path.insert(0, HERE)      # order.py does "from pizzaReceipt import *"
import pizzaReceipt  # noqa: E402

# Every check appends {check, input, expected, actual, result} here.
# work/R35-T002/check.py writes this list into the evidence file.
REPORT = []
# Precondition -> (file, [line numbers], code), filled by PreconditionTests.
SOURCE_LINES = {}

# ---------------------------------------------------------------------------
# The questions order.py asks (copied from its input() calls)
# ---------------------------------------------------------------------------
ASK_ORDER = "Do you want to order a pizza? "
ASK_SIZE = "Choose a size: "
ASK_TOPPING = ('Type in one of our toppings to add it to your pizza. To see the list of '
               'toppings, enter "LIST". When you are done adding toppings, enter "X" ')
ASK_TOPPING_AGAIN = ASK_TOPPING + "\n \n"
ASK_CONTINUE = "Do you want to continue ordering? "

MENU_LINE = ("('ONION', 'TOMATO', 'GREEN PEPPER', 'MUSHROOM', 'OLIVE', 'SPINACH', "
             "'BROCCOLI', 'PINEAPPLE', 'HOT PEPPER', 'PEPPERONI', 'HAM', 'BACON', "
             "'GROUND BEEF', 'CHICKEN', 'SAUSAGE')")

# ---------------------------------------------------------------------------
# Fixtures: literal inputs (the answers typed, in order)
# ---------------------------------------------------------------------------
SMALLEST = ["No"]                                   # no pizza at all -> empty order
SMALLEST_PIZZA = ["yES", "y", "s", "x", "n"]        # one small pizza, no toppings
ORDINARY = ["Yes", "m", "pepperoni", "Onion", "X", "y", "XL", "ham", "x", "No"]

# Independently calculated output for ORDINARY.
#   M 9.99 + XL 13.99 = 23.98 before tax (2 and 1 toppings: no extra charge)
#   tax   = 23.98 * 0.13 = 3.1174  -> "3.12"
#   total = 23.98 * 1.13 = 27.0974 -> "27.10"
ORDINARY_ORDER = [("M", ["pepperoni", "Onion"]), ("XL", ["ham"])]
ORDINARY_PRINTED = (
    "\n"
    "PEPPERONI\n"
    "Added PEPPERONI to your pizza\n"
    "ONION\n"
    "Added ONION to your pizza\n"
    "[('M', ['pepperoni', 'Onion'])]\n"
    "\n"
    "HAM\n"
    "Added HAM to your pizza\n"
    "[('M', ['pepperoni', 'Onion']), ('XL', ['ham'])]\n"
    "Your order: \n"
    "Pizza 1: M  \t\t\t   9.99\n"
    "- pepperoni\n"
    "- Onion\n"
    "Pizza 2: XL  \t\t\t  13.99\n"
    "- ham\n"
    "Tax:\t\t\t\t\t   3.12\n"
    "Total:\t\t\t\t\t  27.10\n"
)
# Independently calculated output for SMALLEST_PIZZA.
#   S 7.99; tax 7.99 * 0.13 = 1.0387 -> "1.04"; total 7.99 * 1.13 = 9.0287 -> "9.03"
SMALLEST_PIZZA_PRINTED = (
    "\n"
    "[('S', [])]\n"
    "Your order: \n"
    "Pizza 1: S  \t\t\t   7.99\n"
    "Tax:\t\t\t\t\t   1.04\n"
    "Total:\t\t\t\t\t  9.03\n"
)

# Each precondition the tests rely on: (description, file, exact code, how many lines).
PRECONDITIONS = [
    ("the order starts empty (fixture anchor)",
     "order.py", "pizza_lst = []", 1),
    ("pizza_lst_current is declared but never used again (fixture anchor)",
     "order.py", "pizza_lst_current = []", 1),
    ("accepted yes answers, exact letter case",
     "order.py", 'list_order_yes = ["Yes", "yes", "Y", "y", "YES"]', 1),
    ("accepted no answers, exact letter case (Q but not q)",
     "order.py", 'list_order_no = ["No", "no", "Q", "NO", "N", "n"]', 1),
    ("an unknown yes/no answer is asked again (first question, continue question)",
     "order.py", "while (order not in list_order_yes) and (order not in list_order_no):", 2),
    ("sizes are S, M, L, XL in any letter case (first pizza, later pizzas)",
     "order.py", 'while size.upper() not in ["S", "M", "L", "XL"]:', 2),
    ("an unknown first topping is asked again",
     "order.py", 'while (topping.upper() != "X") and (topping.upper() != "LIST") '
                 'and (topping.upper() not in TOPPINGS):', 1),
    ("toppings are saved exactly as typed",
     "order.py", "toppings_lst.append(topping)", 1),
    ("the size is saved in upper case",
     "order.py", "pizza_lst.append((size.upper(), toppings_lst))", 1),
    ("the finished order is passed to generateReceipt",
     "order.py", "generateReceipt(pizza_lst)", 1),
    ("an empty order prints the sentinel message",
     "pizzaReceipt.py", 'print("You did not order anything")', 1),
    ("an empty order then stops the program with exit()",
     "pizzaReceipt.py", "exit()", 1),
    ("more than three toppings are charged extra",
     "pizzaReceipt.py", "if len(pizzaOrder[pizza][1]) > 3:", 1),
]

# The boundary table: every supported boundary and the test that asserts it.
BOUNDARIES = [
    ("order / continue answer", "accepted", "Yes, No (ordinary)", "used as given",
     "order.py list_order_yes / list_order_no", "test_ordinary_order_exact_output"),
    ("order / continue answer", "accepted boundary", "Q (shortest 'no'), y, n", "used as given",
     "order.py list_order_no", "test_single_letter_Q_means_no"),
    ("order / continue answer", "not accepted", "q, yES, maybe", "asked again",
     "order.py yes/no while-loops", "test_lowercase_q_is_asked_again"),
    ("size", "accepted boundary", "S and XL (ends of the list), any case", "saved upper case",
     "order.py size while-loops + pizza_lst.append", "test_sizes_S_and_XL_any_case"),
    ("size", "not accepted", "XXL, empty answer, medium", "asked again",
     "order.py size while-loops", "test_unknown_sizes_are_asked_again"),
    ("number of pizzas", "smallest", "0 (answer No first)",
     "empty list to generateReceipt -> 'You did not order anything' + exit()",
     "order.py pizza_lst = [] + pizzaReceipt.py empty-order check", "test_smallest_input_no_pizza"),
    ("number of toppings", "smallest", "0 (X straight away)", "pizza with an empty topping list",
     "order.py topping while-loops", "test_smallest_pizza_exact_output"),
    ("number of toppings", "boundary", "3 toppings", "no extra charge",
     "pizzaReceipt.py more-than-three check", "test_three_toppings_no_extra_charge"),
    ("number of toppings", "boundary", "4 toppings", "accepted (no maximum), 1 extra charge",
     "pizzaReceipt.py more-than-three check", "test_four_toppings_accepted_with_extra_charge"),
    ("topping", "accepted", "LIST in any case", "menu printed, nothing added",
     "order.py LIST branch", "test_LIST_shows_menu_and_adds_nothing"),
    ("topping", "not accepted (first topping)", "cheese", "asked again",
     "order.py first-topping while-loop", "test_unknown_first_topping_is_asked_again"),
    ("topping", "not accepted (later topping)", "cheese", "asked again (original code froze)",
     "order.py topping loop", "test_unknown_later_topping_is_asked_again"),
]


class FakeKeyboard:
    """Replaces input(): records each question and types the next answer."""

    def __init__(self, answers):
        self.answers = list(answers)
        self.questions = []

    def __call__(self, prompt=""):
        self.questions.append(prompt)
        if not self.answers:
            # Same error the real input() raises when there is nothing left to read.
            raise EOFError("the test ran out of answers")
        return self.answers.pop(0)


class Run:
    """What happened during one run of order.py."""

    def __init__(self, order, printed, questions, stopped_by_exit, module_globals):
        self.order = order                    # the list passed to generateReceipt
        self.printed = printed                # everything printed
        self.questions = questions            # every question asked, in order
        self.stopped_by_exit = stopped_by_exit
        self.module_globals = module_globals  # order.py's variables (None if it exited)


def run_order(answers):
    """Run order.py once in this process with the fake keyboard."""
    keyboard = FakeKeyboard(answers)
    printed = io.StringIO()
    receipt = mock.Mock(wraps=pizzaReceipt.generateReceipt)  # records the call, still prints
    module_globals, stopped_by_exit = None, False
    with mock.patch("builtins.input", keyboard), \
            mock.patch.object(pizzaReceipt, "generateReceipt", receipt), \
            redirect_stdout(printed):
        try:
            module_globals = runpy.run_path(ORDER, run_name="__main__")
        except SystemExit:
            stopped_by_exit = True
    order = receipt.call_args[0][0] if receipt.called else None
    return Run(order, printed.getvalue(), keyboard.questions, stopped_by_exit, module_globals)


def run_order_as_program(answers, time_limit=5):
    """Run order.py as a separate program, typing the answers, with a time limit.

    Returns ("finished", printed text) or ("froze", None).
    """
    try:
        done = subprocess.run([sys.executable, ORDER], input="\n".join(answers) + "\n",
                              capture_output=True, text=True, cwd=HERE, timeout=time_limit)
        return "finished", done.stdout
    except subprocess.TimeoutExpired:
        return "froze", None


class BoundaryTest(unittest.TestCase):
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


class PreconditionTests(BoundaryTest):
    """Each precondition is named together with the source line(s) that set it up."""

    def test_each_precondition_is_set_up_by_its_source_lines(self):
        for description, filename, code, expected_count in PRECONDITIONS:
            with open(os.path.join(HERE, filename)) as f:
                lines = f.read().splitlines()
            with self.subTest(precondition=description):
                # Compare code only: ignore indentation and any trailing # comment.
                found = [n for n, line in enumerate(lines, start=1)
                         if line.split("#")[0].strip() == code]
                where = ", ".join("%s:L%d" % (filename, n) for n in found) or "not found"
                SOURCE_LINES[description] = (filename, found, code)
                self.check("precondition: %s (%s), lines found" % (description, where),
                           code, expected_count, len(found))


class OrderAnswerBoundaryTests(BoundaryTest):
    """Do you want to order / continue? Exact-case lists on order.py lines 9-10."""

    def test_smallest_input_no_pizza(self):
        run = run_order(SMALLEST)
        self.check("No: order passed to generateReceipt", SMALLEST, [], run.order)
        self.check("No: printed output", SMALLEST, "You did not order anything\n", run.printed)
        self.check("No: program stopped by exit()", SMALLEST, True, run.stopped_by_exit)
        self.check("No: questions asked", SMALLEST, [ASK_ORDER], run.questions)

    def test_single_letter_Q_means_no(self):
        run = run_order(["Q"])
        self.check("Q: order passed to generateReceipt", ["Q"], [], run.order)
        self.check("Q: questions asked", ["Q"], [ASK_ORDER], run.questions)

    def test_lowercase_q_is_asked_again(self):
        answers = ["q", "N"]
        run = run_order(answers)
        self.check("q then N: questions asked", answers, [ASK_ORDER, ASK_ORDER], run.questions)
        self.check("q then N: order passed to generateReceipt", answers, [], run.order)

    def test_invalid_continue_answer_is_asked_again(self):
        # order.py line 68 re-asks with the first question's wording, not "continue".
        answers = ["Yes", "S", "X", "maybe", "No"]
        run = run_order(answers)
        self.check("continue 'maybe': questions asked", answers,
                   [ASK_ORDER, ASK_SIZE, ASK_TOPPING, ASK_CONTINUE, ASK_ORDER], run.questions)
        self.check("continue 'maybe': order", answers, [("S", [])], run.order)


class SizeBoundaryTests(BoundaryTest):
    """Sizes S, M, L, XL in any letter case (order.py size while-loops)."""

    def test_sizes_S_and_XL_any_case(self):
        answers = ["Yes", "xl", "X", "y", "S", "X", "No"]
        run = run_order(answers)
        self.check("xl and S: order (sizes saved upper case)", answers,
                   [("XL", []), ("S", [])], run.order)
        self.check("xl and S: size questions asked", answers, 2, run.questions.count(ASK_SIZE))

    def test_unknown_sizes_are_asked_again(self):
        answers = ["Yes", "XXL", "", "medium", "M", "X", "No"]
        run = run_order(answers)
        self.check("XXL, '', medium, M: size questions asked", answers, 4,
                   run.questions.count(ASK_SIZE))
        self.check("XXL, '', medium, M: order", answers, [("M", [])], run.order)


class ToppingBoundaryTests(BoundaryTest):
    """Toppings: one of TOPPINGS in any case, LIST, or X to finish."""

    def test_smallest_pizza_exact_output(self):
        # Also: "yES" is not an accepted yes (asked again), "y" is.
        run = run_order(SMALLEST_PIZZA)
        self.check("one S pizza, no toppings: order", SMALLEST_PIZZA, [("S", [])], run.order)
        self.check("one S pizza, no toppings: questions asked", SMALLEST_PIZZA,
                   [ASK_ORDER, ASK_ORDER, ASK_SIZE, ASK_TOPPING, ASK_CONTINUE], run.questions)
        self.check("one S pizza, no toppings: printed output", SMALLEST_PIZZA,
                   SMALLEST_PIZZA_PRINTED, run.printed)

    def test_three_toppings_no_extra_charge(self):
        answers = ["Yes", "S", "ham", "BACON", "Onion", "X", "No"]
        run = run_order(answers)
        self.check("3 toppings: order (toppings saved as typed)", answers,
                   [("S", ["ham", "BACON", "Onion"])], run.order)
        self.check("3 toppings: extra-topping lines", answers, 0,
                   run.printed.count("Extra Topping"))
        # 7.99 * 1.13 = 9.0287 -> 9.03
        self.check("3 toppings: total line", answers, "Total:\t\t\t\t\t  9.03",
                   run.printed.splitlines()[-1])

    def test_four_toppings_accepted_with_extra_charge(self):
        answers = ["Yes", "S", "ham", "BACON", "Onion", "tomato", "X", "No"]
        run = run_order(answers)
        self.check("4 toppings: order (no maximum)", answers,
                   [("S", ["ham", "BACON", "Onion", "tomato"])], run.order)
        self.check("4 toppings: extra-topping lines", answers,
                   ["Extra Topping (S)\t\t   0.50"],
                   [line for line in run.printed.splitlines() if line.startswith("Extra")])
        # (7.99 + 0.50) * 1.13 = 9.5937 -> 9.59
        self.check("4 toppings: total line", answers, "Total:\t\t\t\t\t  9.59",
                   run.printed.splitlines()[-1])

    def test_LIST_shows_menu_and_adds_nothing(self):
        answers = ["Yes", "M", "list", "X", "No"]
        run = run_order(answers)
        self.check("list: menu printed", answers, True,
                   "LIST\n" + MENU_LINE + "\n" in run.printed)
        self.check("list: order", answers, [("M", [])], run.order)

    def test_unknown_first_topping_is_asked_again(self):
        answers = ["Yes", "M", "cheese", "ham", "X", "No"]
        run = run_order(answers)
        self.check("first topping 'cheese': topping questions asked", answers,
                   [ASK_TOPPING, ASK_TOPPING, ASK_TOPPING_AGAIN],
                   [q for q in run.questions if q.startswith("Type in")])
        self.check("first topping 'cheese': order", answers, [("M", ["ham"])], run.order)

    def test_unknown_later_topping_is_asked_again(self):
        # Same rule as the first topping: an unknown topping is asked again.
        # Run as a separate program with a time limit, because the original
        # code loops forever here without asking anything.
        answers = ["Yes", "S", "HAM", "cheese", "X", "No"]
        status, printed = run_order_as_program(answers)
        self.check("later topping 'cheese': program", answers, "finished", status)
        self.check("later topping 'cheese': order printed", answers, True,
                   printed is not None and "[('S', ['HAM'])]" in printed)


class OrdinaryOrderTests(BoundaryTest):
    """One ordinary two-pizza order, checked line by line."""

    def test_ordinary_order_exact_output(self):
        run = run_order(ORDINARY)
        self.check("ordinary: order passed to generateReceipt", ORDINARY,
                   ORDINARY_ORDER, run.order)
        self.check("ordinary: printed output", ORDINARY, ORDINARY_PRINTED, run.printed)
        self.check("ordinary: the list passed is pizza_lst itself", ORDINARY, True,
                   run.module_globals is not None and run.order is run.module_globals["pizza_lst"])
        self.check("ordinary: pizza_lst_current unchanged", ORDINARY, [],
                   run.module_globals["pizza_lst_current"] if run.module_globals else None)


if __name__ == "__main__":
    unittest.main(verbosity=2)
