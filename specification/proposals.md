# Proposals · not implemented

Nothing marked **Proposed** here works today. Working rules are in
[semantics.md](semantics.md). Each "today" result below was observed by running
the checker and interpreter. Runnable programs are in [examples](../examples).

## 1. More for examples

`example` now works. See [semantics](semantics.md) and the runnable
[bakery](../examples/bakery.nl). Still **proposed**:

- Require an example for every `?` and `??` default, so the decisions hidden in
  two small symbols are always in front of the reviewer. Existing programs
  such as `contracts.nl` would need examples first.
- Accept lists, models and methods.

### What examples reveal in the bakery program

These are today's results from `geinerality_proble.nl`:

| Call | Result | Question for the author |
| --- | --- | --- |
| `bulkPrice(200, 101)` | 200 | An order of 101 is charged for 1. Should it fail? |
| `bulkPrice(200, -4)` | 200 | A negative order is charged for 1. Should it fail? |
| `discount(1999, 12)` | 0 | A loyal customer gets nothing below 2000. Intended? |
| `discount(10000, 10)` | 1250 | 1000 for size plus 250 for loyalty. Should they add up? |

## 2. One way to do each thing

**Proposed** principle: every job has one form, and it is the shortest. Another
form is either longer to write or rejected with an error naming the right one.

| Job | Keep | Also works today | Proposed change |
| --- | --- | --- | --- |
| Use an action | `intAPrint();` | `intA.Print();` | Allow the dot only when the name is ambiguous |
| Visit each item | `listIntAEach() { ... }` with `this` | `For(intVPrint)` | Reject `For(intVPrint)`. Name the item only for nested loops |
| Change or copy items | `listIntAFor(intV => intV + 1, listIntB);` | `ForUpdate(...)`, `For(this = ...)` | Reject both. To change in place, name the same list twice |
| Go backwards | `listIntAEach(end, 0, -1) { ... }` (new) | `For(end, 0, -1);`, which changes later loops | Reject the remembered range |
| Give a result | `intResult = ...;` | `return ...;` | Reject `return`. Every function names its result |
| Test a value | `ifIntAOver(5) { ... }` | `ifIntAOver(5, thisPrint());` | Reject the one-line form |
| Refer to the current item | `this`, as in `loop(1, 15) { thisPrint(); }` | A name, as in `loop(1, 15, intRow)` | Leave. The name is longer and needed only for nested loops. Outside loops, use names |
| Same default twice | `? 1 ?? 1` | `??? 1` | Remove `???` |

The costs: dropping `return` means early exits become `else` branches, and
existing files such as `contracts.nl` and `demo.nl` need rewriting. Changes
should ship with an error message that shows the replacement, so agents can
correct themselves.

## 3. Holes found

| Hole | Today | Proposed |
| --- | --- | --- |
| Misspelled assignment | `intTotal = 5; intTotl = 9;` passes and makes a second variable | Reject a variable that is never read |
| Forgotten result | A function that never sets its result returns 0 | Require every path to set the result |
| Swapped values | `intAmountPay(intBalance, intLeft)` passes the check. All ints are interchangeable | User-defined number types, such as money and count |
| Impossible contract | `intA : > 5 < 3` passes the check | Reject when no value can satisfy the literals |
| Default breaks its own rule | `intA : > 5 ? 1` returns 1. This is documented, for sentinels | Require an example that shows it |
| Loop gives up | `untilMax(3)` ends silently when the condition never became true | Require an `else` block for that case |
| No division | `/` is rejected | Add whole-number division that fails on 0 and rounds down, to match `%` |
| No portable number to text | `"n=" + intA` is rejected. `String` works only in WinUI windows | Make the `String` action portable |
| Misleading error | `intAString(stringB);` reports that `stringB` does not exist, instead of that `String` is unavailable | Name the unavailable action |

## 4. Suggested order

1. The forgotten result, unread variable and impossible contract checks. They
   add safety without new syntax.
2. Division and portable `String`.
3. One form per job, one row at a time, updating the existing programs.
4. User-defined number types, which need the most design.
