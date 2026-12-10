# R35-T002 evidence: Pizza Order boundary tests

- Run: baseline, before order.py was edited
- Command: `python3 work/R35-T002/check.py --baseline`
- Date (UTC): 2026-12-09 05:13:12
- Tests run: 14, passed: 13, failures: 1, errors: 0 -> **FAIL**

## Tool versions

| tool | version |
|---|---|
| python | 3.13.18 |
| platform | Linux-6.18.44-fc-v1422-x86_64-with-glibc2.39 |
| third-party packages | none needed |

## Preconditions and the source lines that set each one up

| precondition | source line(s) | code |
|---|---|---|
| the order starts empty (fixture anchor) | order.py:L6 | `pizza_lst = []` |
| pizza_lst_current is declared but never used again (fixture anchor) | order.py:L7 | `pizza_lst_current = []` |
| accepted yes answers, exact letter case | order.py:L9 | `list_order_yes = ["Yes", "yes", "Y", "y", "YES"]` |
| accepted no answers, exact letter case (Q but not q) | order.py:L10 | `list_order_no = ["No", "no", "Q", "NO", "N", "n"]` |
| an unknown yes/no answer is asked again (first question, continue question) | order.py:L18, order.py:L67 | `while (order not in list_order_yes) and (order not in list_order_no):` |
| sizes are S, M, L, XL in any letter case (first pizza, later pizzas) | order.py:L27, order.py:L77 | `while size.upper() not in ["S", "M", "L", "XL"]:` |
| an unknown first topping is asked again | order.py:L39 | `while (topping.upper() != "X") and (topping.upper() != "LIST") and (topping.upper() not in TOPPINGS):` |
| toppings are saved exactly as typed | order.py:L56 | `toppings_lst.append(topping)` |
| the size is saved in upper case | order.py:L61 | `pizza_lst.append((size.upper(), toppings_lst))` |
| the finished order is passed to generateReceipt | order.py:L80 | `generateReceipt(pizza_lst)` |
| an empty order prints the sentinel message | pizzaReceipt.py:L16 | `print("You did not order anything")` |
| an empty order then stops the program with exit() | pizzaReceipt.py:L17 | `exit()` |
| more than three toppings are charged extra | pizzaReceipt.py:L59 | `if len(pizzaOrder[pizza][1]) > 3:` |

## Boundary table (each row is asserted by the named test)

| input | side | value | behaviour | source | test |
|---|---|---|---|---|---|
| order / continue answer | accepted | Yes, No (ordinary) | used as given | order.py list_order_yes / list_order_no | test_ordinary_order_exact_output |
| order / continue answer | accepted boundary | Q (shortest 'no'), y, n | used as given | order.py list_order_no | test_single_letter_Q_means_no |
| order / continue answer | not accepted | q, yES, maybe | asked again | order.py yes/no while-loops | test_lowercase_q_is_asked_again |
| size | accepted boundary | S and XL (ends of the list), any case | saved upper case | order.py size while-loops + pizza_lst.append | test_sizes_S_and_XL_any_case |
| size | not accepted | XXL, empty answer, medium | asked again | order.py size while-loops | test_unknown_sizes_are_asked_again |
| number of pizzas | smallest | 0 (answer No first) | empty list to generateReceipt -> 'You did not order anything' + exit() | order.py pizza_lst = [] + pizzaReceipt.py empty-order check | test_smallest_input_no_pizza |
| number of toppings | smallest | 0 (X straight away) | pizza with an empty topping list | order.py topping while-loops | test_smallest_pizza_exact_output |
| number of toppings | boundary | 3 toppings | no extra charge | pizzaReceipt.py more-than-three check | test_three_toppings_no_extra_charge |
| number of toppings | boundary | 4 toppings | accepted (no maximum), 1 extra charge | pizzaReceipt.py more-than-three check | test_four_toppings_accepted_with_extra_charge |
| topping | accepted | LIST in any case | menu printed, nothing added | order.py LIST branch | test_LIST_shows_menu_and_adds_nothing |
| topping | not accepted (first topping) | cheese | asked again | order.py first-topping while-loop | test_unknown_first_topping_is_asked_again |
| topping | not accepted (later topping) | cheese | asked again (original code froze) | order.py topping loop | test_unknown_later_topping_is_asked_again |

## Inputs (fixtures)

- **smallest** (no pizza): `['No']`
- **smallest pizza** (one S, no toppings): `['yES', 'y', 's', 'x', 'n']`
- **ordinary** (two pizzas): `['Yes', 'm', 'pepperoni', 'Onion', 'X', 'y', 'XL', 'ham', 'x', 'No']`
- keyboard: `input()` is replaced by a fake keyboard that types these answers

## Expected vs actual

| check | input | expected | actual | result |
|---|---|---|---|---|
| continue 'maybe': questions asked | `['Yes', 'S', 'X', 'maybe', 'No']` | `['Do you want to order a pizza? ', 'Choose a size: ', 'Type in one of our toppings to add it to your pizza. To see the list of toppings, enter "LIST". When you are done adding toppings, enter "X" ', 'Do you want to continue ordering? ', 'Do you want to order a pizza? ']` | `['Do you want to order a pizza? ', 'Choose a size: ', 'Type in one of our toppings to add it to your pizza. To see the list of toppings, enter "LIST". When you are done adding toppings, enter "X" ', 'Do you want to continue ordering? ', 'Do you want to order a pizza? ']` | PASS |
| continue 'maybe': order | `['Yes', 'S', 'X', 'maybe', 'No']` | `[('S', [])]` | `[('S', [])]` | PASS |
| q then N: questions asked | `['q', 'N']` | `['Do you want to order a pizza? ', 'Do you want to order a pizza? ']` | `['Do you want to order a pizza? ', 'Do you want to order a pizza? ']` | PASS |
| q then N: order passed to generateReceipt | `['q', 'N']` | `[]` | `[]` | PASS |
| Q: order passed to generateReceipt | `['Q']` | `[]` | `[]` | PASS |
| Q: questions asked | `['Q']` | `['Do you want to order a pizza? ']` | `['Do you want to order a pizza? ']` | PASS |
| No: order passed to generateReceipt | `['No']` | `[]` | `[]` | PASS |
| No: printed output | `['No']` | `'You did not order anything\n'` | `'You did not order anything\n'` | PASS |
| No: program stopped by exit() | `['No']` | `True` | `True` | PASS |
| No: questions asked | `['No']` | `['Do you want to order a pizza? ']` | `['Do you want to order a pizza? ']` | PASS |
| ordinary: order passed to generateReceipt | `['Yes', 'm', 'pepperoni', 'Onion', 'X', 'y', 'XL', 'ham', 'x', 'No']` | `[('M', ['pepperoni', 'Onion']), ('XL', ['ham'])]` | `[('M', ['pepperoni', 'Onion']), ('XL', ['ham'])]` | PASS |
| ordinary: printed output | `['Yes', 'm', 'pepperoni', 'Onion', 'X', 'y', 'XL', 'ham', 'x', 'No']` | `"\nPEPPERONI\nAdded PEPPERONI to your pizza\nONION\nAdded ONION to your pizza\n[('M', ['pepperoni', 'Onion'])]\n\nHAM\nAdded HAM to your pizza\n[('M', ['pepperoni', 'Onion']), ('XL', ['ham'])]\nYour order: \nPizza 1: M  \t\t\t   9.99\n- pepperoni\n- Onion\nPizza 2: XL  \t\t\t  13.99\n- ham\nTax:\t\t\t\t\t   3.12\nTotal:\t\t\t\t\t  27.10\n"` | `"\nPEPPERONI\nAdded PEPPERONI to your pizza\nONION\nAdded ONION to your pizza\n[('M', ['pepperoni', 'Onion'])]\n\nHAM\nAdded HAM to your pizza\n[('M', ['pepperoni', 'Onion']), ('XL', ['ham'])]\nYour order: \nPizza 1: M  \t\t\t   9.99\n- pepperoni\n- Onion\nPizza 2: XL  \t\t\t  13.99\n- ham\nTax:\t\t\t\t\t   3.12\nTotal:\t\t\t\t\t  27.10\n"` | PASS |
| ordinary: the list passed is pizza_lst itself | `['Yes', 'm', 'pepperoni', 'Onion', 'X', 'y', 'XL', 'ham', 'x', 'No']` | `True` | `True` | PASS |
| ordinary: pizza_lst_current unchanged | `['Yes', 'm', 'pepperoni', 'Onion', 'X', 'y', 'XL', 'ham', 'x', 'No']` | `[]` | `[]` | PASS |
| precondition: the order starts empty (fixture anchor) (order.py:L6), lines found | `pizza_lst = []` | `1` | `1` | PASS |
| precondition: pizza_lst_current is declared but never used again (fixture anchor) (order.py:L7), lines found | `pizza_lst_current = []` | `1` | `1` | PASS |
| precondition: accepted yes answers, exact letter case (order.py:L9), lines found | `list_order_yes = ["Yes", "yes", "Y", "y", "YES"]` | `1` | `1` | PASS |
| precondition: accepted no answers, exact letter case (Q but not q) (order.py:L10), lines found | `list_order_no = ["No", "no", "Q", "NO", "N", "n"]` | `1` | `1` | PASS |
| precondition: an unknown yes/no answer is asked again (first question, continue question) (order.py:L18, order.py:L67), lines found | `while (order not in list_order_yes) and (order not in list_order_no):` | `2` | `2` | PASS |
| precondition: sizes are S, M, L, XL in any letter case (first pizza, later pizzas) (order.py:L27, order.py:L77), lines found | `while size.upper() not in ["S", "M", "L", "XL"]:` | `2` | `2` | PASS |
| precondition: an unknown first topping is asked again (order.py:L39), lines found | `while (topping.upper() != "X") and (topping.upper() != "LIST") and (topping.upper() not in TOPPINGS):` | `1` | `1` | PASS |
| precondition: toppings are saved exactly as typed (order.py:L56), lines found | `toppings_lst.append(topping)` | `1` | `1` | PASS |
| precondition: the size is saved in upper case (order.py:L61), lines found | `pizza_lst.append((size.upper(), toppings_lst))` | `1` | `1` | PASS |
| precondition: the finished order is passed to generateReceipt (order.py:L80), lines found | `generateReceipt(pizza_lst)` | `1` | `1` | PASS |
| precondition: an empty order prints the sentinel message (pizzaReceipt.py:L16), lines found | `print("You did not order anything")` | `1` | `1` | PASS |
| precondition: an empty order then stops the program with exit() (pizzaReceipt.py:L17), lines found | `exit()` | `1` | `1` | PASS |
| precondition: more than three toppings are charged extra (pizzaReceipt.py:L59), lines found | `if len(pizzaOrder[pizza][1]) > 3:` | `1` | `1` | PASS |
| xl and S: order (sizes saved upper case) | `['Yes', 'xl', 'X', 'y', 'S', 'X', 'No']` | `[('XL', []), ('S', [])]` | `[('XL', []), ('S', [])]` | PASS |
| xl and S: size questions asked | `['Yes', 'xl', 'X', 'y', 'S', 'X', 'No']` | `2` | `2` | PASS |
| XXL, '', medium, M: size questions asked | `['Yes', 'XXL', '', 'medium', 'M', 'X', 'No']` | `4` | `4` | PASS |
| XXL, '', medium, M: order | `['Yes', 'XXL', '', 'medium', 'M', 'X', 'No']` | `[('M', [])]` | `[('M', [])]` | PASS |
| list: menu printed | `['Yes', 'M', 'list', 'X', 'No']` | `True` | `True` | PASS |
| list: order | `['Yes', 'M', 'list', 'X', 'No']` | `[('M', [])]` | `[('M', [])]` | PASS |
| 4 toppings: order (no maximum) | `['Yes', 'S', 'ham', 'BACON', 'Onion', 'tomato', 'X', 'No']` | `[('S', ['ham', 'BACON', 'Onion', 'tomato'])]` | `[('S', ['ham', 'BACON', 'Onion', 'tomato'])]` | PASS |
| 4 toppings: extra-topping lines | `['Yes', 'S', 'ham', 'BACON', 'Onion', 'tomato', 'X', 'No']` | `['Extra Topping (S)\t\t   0.50']` | `['Extra Topping (S)\t\t   0.50']` | PASS |
| 4 toppings: total line | `['Yes', 'S', 'ham', 'BACON', 'Onion', 'tomato', 'X', 'No']` | `'Total:\t\t\t\t\t  9.59'` | `'Total:\t\t\t\t\t  9.59'` | PASS |
| one S pizza, no toppings: order | `['yES', 'y', 's', 'x', 'n']` | `[('S', [])]` | `[('S', [])]` | PASS |
| one S pizza, no toppings: questions asked | `['yES', 'y', 's', 'x', 'n']` | `['Do you want to order a pizza? ', 'Do you want to order a pizza? ', 'Choose a size: ', 'Type in one of our toppings to add it to your pizza. To see the list of toppings, enter "LIST". When you are done adding toppings, enter "X" ', 'Do you want to continue ordering? ']` | `['Do you want to order a pizza? ', 'Do you want to order a pizza? ', 'Choose a size: ', 'Type in one of our toppings to add it to your pizza. To see the list of toppings, enter "LIST". When you are done adding toppings, enter "X" ', 'Do you want to continue ordering? ']` | PASS |
| one S pizza, no toppings: printed output | `['yES', 'y', 's', 'x', 'n']` | `"\n[('S', [])]\nYour order: \nPizza 1: S  \t\t\t   7.99\nTax:\t\t\t\t\t   1.04\nTotal:\t\t\t\t\t  9.03\n"` | `"\n[('S', [])]\nYour order: \nPizza 1: S  \t\t\t   7.99\nTax:\t\t\t\t\t   1.04\nTotal:\t\t\t\t\t  9.03\n"` | PASS |
| 3 toppings: order (toppings saved as typed) | `['Yes', 'S', 'ham', 'BACON', 'Onion', 'X', 'No']` | `[('S', ['ham', 'BACON', 'Onion'])]` | `[('S', ['ham', 'BACON', 'Onion'])]` | PASS |
| 3 toppings: extra-topping lines | `['Yes', 'S', 'ham', 'BACON', 'Onion', 'X', 'No']` | `0` | `0` | PASS |
| 3 toppings: total line | `['Yes', 'S', 'ham', 'BACON', 'Onion', 'X', 'No']` | `'Total:\t\t\t\t\t  9.03'` | `'Total:\t\t\t\t\t  9.03'` | PASS |
| first topping 'cheese': topping questions asked | `['Yes', 'M', 'cheese', 'ham', 'X', 'No']` | `['Type in one of our toppings to add it to your pizza. To see the list of toppings, enter "LIST". When you are done adding toppings, enter "X" ', 'Type in one of our toppings to add it to your pizza. To see the list of toppings, enter "LIST". When you are done adding toppings, enter "X" ', 'Type in one of our toppings to add it to your pizza. To see the list of toppings, enter "LIST". When you are done adding toppings, enter "X" \n \n']` | `['Type in one of our toppings to add it to your pizza. To see the list of toppings, enter "LIST". When you are done adding toppings, enter "X" ', 'Type in one of our toppings to add it to your pizza. To see the list of toppings, enter "LIST". When you are done adding toppings, enter "X" ', 'Type in one of our toppings to add it to your pizza. To see the list of toppings, enter "LIST". When you are done adding toppings, enter "X" \n \n']` | PASS |
| first topping 'cheese': order | `['Yes', 'M', 'cheese', 'ham', 'X', 'No']` | `[('M', ['ham'])]` | `[('M', ['ham'])]` | PASS |
| later topping 'cheese': program | `['Yes', 'S', 'HAM', 'cheese', 'X', 'No']` | `finished` | `froze` | FAIL |

## unittest output

```
test_invalid_continue_answer_is_asked_again (OrderBoundaryTest.OrderAnswerBoundaryTests.test_invalid_continue_answer_is_asked_again) ... ok
test_lowercase_q_is_asked_again (OrderBoundaryTest.OrderAnswerBoundaryTests.test_lowercase_q_is_asked_again) ... ok
test_single_letter_Q_means_no (OrderBoundaryTest.OrderAnswerBoundaryTests.test_single_letter_Q_means_no) ... ok
test_smallest_input_no_pizza (OrderBoundaryTest.OrderAnswerBoundaryTests.test_smallest_input_no_pizza) ... ok
test_ordinary_order_exact_output (OrderBoundaryTest.OrdinaryOrderTests.test_ordinary_order_exact_output) ... ok
test_each_precondition_is_set_up_by_its_source_lines (OrderBoundaryTest.PreconditionTests.test_each_precondition_is_set_up_by_its_source_lines) ... ok
test_sizes_S_and_XL_any_case (OrderBoundaryTest.SizeBoundaryTests.test_sizes_S_and_XL_any_case) ... ok
test_unknown_sizes_are_asked_again (OrderBoundaryTest.SizeBoundaryTests.test_unknown_sizes_are_asked_again) ... ok
test_LIST_shows_menu_and_adds_nothing (OrderBoundaryTest.ToppingBoundaryTests.test_LIST_shows_menu_and_adds_nothing) ... ok
test_four_toppings_accepted_with_extra_charge (OrderBoundaryTest.ToppingBoundaryTests.test_four_toppings_accepted_with_extra_charge) ... ok
test_smallest_pizza_exact_output (OrderBoundaryTest.ToppingBoundaryTests.test_smallest_pizza_exact_output) ... ok
test_three_toppings_no_extra_charge (OrderBoundaryTest.ToppingBoundaryTests.test_three_toppings_no_extra_charge) ... ok
test_unknown_first_topping_is_asked_again (OrderBoundaryTest.ToppingBoundaryTests.test_unknown_first_topping_is_asked_again) ... ok
test_unknown_later_topping_is_asked_again (OrderBoundaryTest.ToppingBoundaryTests.test_unknown_later_topping_is_asked_again) ... FAIL

======================================================================
FAIL: test_unknown_later_topping_is_asked_again (OrderBoundaryTest.ToppingBoundaryTests.test_unknown_later_topping_is_asked_again)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/home/user/python-scripts/Pizza Order/OrderBoundaryTest.py", line 351, in test_unknown_later_topping_is_asked_again
    self.check("later topping 'cheese': program", answers, "finished", status)
    ~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/home/user/python-scripts/Pizza Order/OrderBoundaryTest.py", line 226, in check
    self.assertEqual(expected, actual,
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^
                     "%s: expected %r, actual %r" % (name, expected, actual))
                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: 'finished' != 'froze'
- finished
+ froze
 : later topping 'cheese': program: expected 'finished', actual 'froze'

----------------------------------------------------------------------
Ran 14 tests in 5.019s

FAILED (failures=1)
```
