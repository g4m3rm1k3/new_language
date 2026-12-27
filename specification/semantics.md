# NameLang portable core · draft 1

Read with [the guide by example](../docs/guide.md), [the grammar](grammar.ebnf) and [conformance cases](../test.py).
The grammar describes forms. These rules restrict which combinations are legal.
The reference checker is `python compiler.py --check file.nl --json`.
With `--stdin` it reads the text from stdin and uses `file.nl` only to find imports.
It parses and generates in memory without executing the program or writing output.
It checks the listed targets, or Python when there is no target line.
`--target csharp` or `--target python` overrides that selection for one check.

## 1. Lexical rules and resolution

Source is UTF-8. Names are case-sensitive. Skip spaces, tabs, CR, LF and
`//` comments outside strings. `/* ... */` is a comment that may span lines or sit
between two tokens. It ends at the first `*/`, so it does not nest, and leaving it
open is an error. A backslash in a string is literal. A string with
a `"` inside stands between single quotes, and only such a string may. Scan
multi-character symbols before their prefixes. An attached `?` before a
capitalized name belongs to the word. In `int?Age` it denotes nullability.
After a requirement, `?`, `??` and `???` introduce defaults.

Keywords are contextual. Declaration heads are `target using from as enum
interface implements model function example private`. Control and expression words include
`if elseIf else ElseIf Else loop untilMax return this self print printLine and or end global`. Python additionally
uses `handler` and the `py` prefix. Type names use lowercase ASCII letters.
The built-in types and `list map this self end global if else loop function return enum interface
implements model print printLine and or true false pi` are unavailable as user type names. Avoid contextual keywords
as identifiers. Use ASCII identifiers for cross-target source.

Resolve a reference in this order.

1. Resolve any `owner::` against enclosing lexical owners. Recognize
   `global` before a capitalized type. Recognize a declared type, optional
   nullable marker and nonempty capitalized variable stem.
2. Resolve `operation.Pocket` as an enum constant when the left side is an
   enum type. For a built-in receiver plus an exact dotted action, use the
   entire variable stem and that action. Model methods use a dot. Resolve
   a model member first as a declared method, then as a typed field with an
   optional attached action.
3. For an undelimited stem, collect every visible action that is a suffix
   leaving at least one character. Actions comprise `HasValue Equals Not
   Length Under Read Over Each Int Add Sum Max Or DivMod AtLeast AtMost Abs Sqrt
   Sin Cos Tan Atan2 Floor Ceiling Round Near Within ToDouble FromJson ToJson Where Every Any
   At Split Has Keys Values Remove Trim Upper Lower
   Before After RemoveStart RemoveEnd StartsWith EndsWith` and top-level
   function names with uppercase initials, including imported names. File-local
   function names are collected before parsing statements. Methods are separate.
   The actions from `DivMod` on count only for the types in the table in section 2,
   so `intFirstRound` and `stringNear` are ordinary names.
4. When candidates compete on a name that is not a number, discard the comparisons
   `Over` and `Under`. Thus `listIntPricesKeepOver` can use `KeepOver`.
   No general guessing by arity, variable existence or declaration order occurs.
   Zero candidates means a plain variable. One means an action. More than one
   is error `NL101` even if only one candidate would type-check.
5. Resolve the variable key by type, nullability and stem in lexical scope.
   Validate the selected action's type and arity. A bare name ending in a
   recognized action cannot declare a variable. Rename it or change the import.

For example, with a visible `priceAdd`, `intUnitPriceAdd` is ambiguous.
`intUnitPrice(+intAmount);` adds to the price. `intUnit.PriceAdd(intAmount);`
calls the user function on the unit. Import aliases can avoid a collision.

## 2. Values and precedence

| Binding strength, high to low | Behavior |
| --- | --- |
| Parentheses and resolved references | Group a value or select a field |
| Unary minus | Right associative |
| `*`, `/`, `%` | Left associative. `/` and `%` are defined below |
| `+`, `-` | Left associative. Two strings permit only concatenation with `+` |
| `=`, `=>` | Statement assignment, item update or lambda syntax only |

Comparisons in signatures are independent constraints on the same parameter.
They do not produce general boolean expressions. A call to
a function, or to an action with one answer, may be used as a value (section 3).

`a / b` is always a double: `7 / 2` is 3.5 and `6 / 2` is 3. An int takes it only after
rounding: `intHalf = 7 / 2 | Round;`. So `intTotal(/2)` is rejected.
`a % b` is the remainder. A nonzero remainder takes the sign of `b`, so
`x % 3` is always 0, 1 or 2 and `-7 % 3` is 2, on every target. Dividing
by 0 with either is an error, reported by the checker when the 0 is literal.

`double` is a 64-bit floating-point number. A literal with a decimal point or exponent
is a double: `0.5`, `2.0`, `1e-7`. An int is accepted where a double is wanted, and an
int combined with a double gives a double. A double never becomes an
int by itself. Use `Round`, `Floor` or `Ceiling`. On doubles `%` takes the sign of the divisor. Doubles are always finite: overflow, division
by 0 and the square root of a negative number are errors. They print with the
shortest digits that identify the value, as JavaScript does: `2`, `0.1`, `1e-7`.
`Not` is the opposite of `Equals` and follows the same rules, except that a bool with a literal keeps
`Equals(false)`. An `if` on `Not` with an enum member needs no `else`.
`Equals`, `Not`, `==` and `!=` reject doubles. Use `Near(value, tolerance)`, `Over` or `Under`.
Sine, cosine, tangent and `Atan2` use the platform's library, so the last digit may
differ between systems.

`bool` is `true` or `false`, set with `=`. The right side may be a whole test:
`boolDeep = doubleZUnder(-5) and intTool(%2)Equals(0);`. A bool is a test by itself:
`if(boolDeep) { }`. For the opposite use `if(boolDeepEquals(false)) { }`. `Equals(true)`
is rejected as a second way to write the same thing. `pi` is a double literal.

| Action | On | Gives |
| --- | --- | --- |
| `DivMod(by, quotient, rest)` | int | The whole number of times, rounded down, and the rest as `%` gives it |
| `AtLeast(low, out)`, `AtMost(high, out)` | int, double | The larger or smaller of the two |
| `Abs(out)` | int, double | The value without its sign |
| `Sqrt` `Sin` `Cos` `Tan` `(out)` | double | Angles are in radians |
| `Atan2(x, out)` | double, the y | The angle of the point (x, y) |
| `Round(places, out)` | double | A double with `places` decimals, a literal from 1 to 10. It rounds the shortest digits that identify the value, and halves go up |
| `Round` `Floor` `Ceiling` `(out)` | double | An int. `Round` sends halves up |
| `Near(value, tolerance)` | double | A test: `value` plus or minus `tolerance`, both ends included |
| `Within(low, high)` | int, double | A test: from `low` up to `high`, both included. `low` above `high` is an error |
| `Where(test, out)` | list | The items that pass the test, in the same order |
| `Every(test, out)` | list | A bool: whether every item passes. An empty list gives true |
| `Any(test, out)` | list | A bool: whether at least one item passes. An empty list gives false |
| `ToDouble(out)` | string | A `double?`, null when the text is not a number |
| `Trim(out)` | string | The text without white space at its start and end |
| `Upper(out)`, `Lower(out)` | string | Every letter that has one capital or small form in that form. Others stay |
| `Before(text, out)`, `After(text, out)` | string | What stands before or after the first `text`. It [fails](#failures) when there is none |
| `RemoveStart(text, out)`, `RemoveEnd(text, out)` | string | Without `text` at that end, once. The same text when it isn't there |
| `StartsWith(text, out)`, `EndsWith(text, out)`, `Has(text, out)` | string | A bool. Letters are compared as they are, with capitals and small letters apart |
| `At(key, out)` | map | A copy of the value. It [fails](#failures) when the key isn't there |
| `Has(key, out)` | map | A bool: whether the key is there |
| `Keys(out)`, `Values(out)` | map | A list of the keys (`listString`) or of the values, in the map's order |
| `Remove(key)` | map | Takes the key out. Nothing happens when it isn't there |
| `FromJson(out)` | string | A model, a list or a map, filled as described under [JSON](#json) |
| `ToJson(out)` | model, list, map | The value as JSON text, written as described under [JSON](#json) |

Integers are signed 32-bit. Overflow is an error. Strings have Unicode
code-point length. Plain defaults are 0, false, empty text and an empty list.
Only int, double, bool, string and enums allow null. Lists compare by element sequence. Models
have value semantics and scalar int, double, bool or string fields with optional nullability
and literal defaults. A model without an interface needs at least one field.
Enums are nominal, have distinct capitalized members, default to their first
member and print its name. There is no implicit conversion to an integer.
Different enum types cannot be compared even when member names match.

A number field can have a rule after its default: `intFlutes = 2 : > 0 ? fail "No flutes";`.
Comparisons and reasons are written as for a [function input](#failures), with number literals only. There is no `?`, `??` or
`???` value. The rule is checked when a model is created, when the field is set in any way (including
a step or a call's destination) and when JSON fills it. A failure leaves the old value.
`null` in a `?` field is accepted. A default must follow its own rule. When the type default of a field without a
default breaks its rule, the model cannot start empty: `toolA;` is rejected, also for a model that
holds one, and a function result of that type must be created as a whole on every path before it is used.
In generated code the C# property and the Python class check the rule, so handwritten code follows it too.
One exception: `new Tool()` in handwritten C# starts with the unchecked type defaults.

### JSON

`stringXFromJson(out)` fills a model, a list or a map and [fails](#failures) when the text does not fit it.
An object fills a map, whose keys are kept as written, or a model. A model's keys are the field names without their type, ignoring case and `_`. An
unknown or repeated key fails. So does a missing key, unless the field has a default, a `?`, a list or a map.
`null` only fits a field with `?`. An int is written without `.` or exponent, a double may be any
finite number, and an enum is its member as text, ignoring case and spaces around it. Nothing is
converted between text, numbers and bools. Two fields of one model with the same name apart from
their type are rejected before the program runs. The reason starts with the place, such as
`"items[1].count"`, and is the same in every target. A broken field rule reads `"items[1].count": ` and its reason.

`ToJson(out)` writes a model, a list or a map as one line of JSON, with a space after `,` and `:`. A model
becomes an object with every field in order. A key is the field's name without its type, in small letters
with `_` between the words: `intToolId` is `tool_id`. A map keeps its keys. An empty value is `null`,
an enum is its member as text, and a number is written as `printLine` writes it. In text only `"`, `\` and
control characters are escaped. `FromJson` reads all of it back.

`list` followed by any built-in, enum or model type is a list of that type:
`listInt`, `listDouble`, `listCustomer`. Every item must have exactly that type.
A list cannot hold lists or interfaces. Items are
copied when they enter and leave a list, so changing an item in a loop does not
change the list. `Each`, `Add`, `Length` and `Equals`
work on every list. `Sum` and `Max` need a `listInt` or `listDouble`. A list prints as `[Ann, Bob]`.

A model field can be any type except an interface: `pointFrom;`, `listPointPath;`,
`pathKind = path.Arc;`. A model must be defined before one that holds it, so a model
cannot hold itself. Dots reach inside: `moveA.pointFrom.doubleX(+0.5);`,
`moveA.listPointPathAdd(pointB);`, `moveA.pointFrom.gap(pointB, doubleOut);`. Storing a
model copies everything in it. A list field starts empty and may be left out when
creating the model. It has no remembered range: copy it to a variable first. `Equals`
rejects models that hold a double, a list or a map anywhere inside.

`map` followed by a type holds values of that type, each under a text: `mapInt`, `mapDouble`,
`mapCustomer`. A map cannot hold lists, maps, interfaces or values that may be empty.
`mapIntA("x", 1, "y", 2);` puts pairs in: a new key goes at the end, and an existing key keeps its
place and gets the new value. `mapIntA();` makes it empty. Keys are compared by code point. A map
filled inside a block must exist before it. `mapIntAEach(stringKey, intValue) { }` runs the block for a copy of
each pair, over the map as it was at the start. It is the only form of `Each` on a map. Values are
copied when they enter and leave, and a map is copied like a list, also as a field, an input or an
answer. `Length` counts the keys. Maps are never compared with `Equals` or `Not`. A map prints as `{x: 1, y: 2}`.

Letters outside English may differ between targets in rare cases: C# gives `Upper` of the Greek letters
with a small iota below them their single capital and leaves `ı` alone. The control characters U+001C to
U+001F are white space for `Trim` in Python only.

There are no dates yet.

## 3. Calls, contracts and destination aliasing

1. Resolve the signature and destination. The receiver supplies the first
   parameter. On a line of its own, the last argument is the destination. Used as a
   value, a call has no destination. Bind intervening
   arguments positionally. Only trailing optional inputs may be omitted: those with `?` in the name, `??` or `???`.
   `null` can stand for any optional input.
2. Read the receiver then supplied inputs left to right before writing the
   destination. Lists and records cross the function boundary as copies.
   Evaluate arithmetic operands left to right. No caller-visible changes occur
   during a portable function body.
3. For each input in declaration order, missing or null selects `??` or `???`. An input with `?` in its name
   stays null and its requirements are skipped. It cannot also have a `??` or `???` default.
   Otherwise test requirements in written order against literals or already
   resolved earlier number inputs. A failure selects `?` or `???`.
   Absent a matching default, fail. Defaults must have the declared type and
   bypass that parameter's requirements. They may be sentinels.
4. Initialize the result to its type default. Run the body in isolation.
   `return expr` supplies the result and exits immediately. Reaching the end uses
   the current result. Every path must set the result with `=` or a call,
   return or fail. A loop may run zero times, so it does not count. A list or model
   result only has to be set or added to somewhere. A one-parameter free function containing a return has
   an implicit integer result. A function that ends with `null` has no result. The parser also permits omitted semicolons on
   a final return before `}`.
5. Validate the result against the original resolved inputs, even if local
   copies changed. A result may have a `?` default. Commit the completed value
   once, copying lists and models. A failed call does not assign its destination.

Consequently `intBalanceDebit(walletA.intAmount, walletA.intAmount);` reads
the old field first. For balance 7 and amount 3 it writes 4. A receiver can
also be its own destination. See the `destination alias` case.

### Functions without a result

`null` in the last place means that a call gives nothing back. Such a call stands on its own line, as the last call of a
chain, in `Each` or after `=>`, and all its arguments are inputs. It is not a value, so `Or` and further calls are rejected.
The function must run SQL, have a requirement that can fail, contain `fail`, or call another function without a result.
Setting `self` in it is rejected, because the change would be lost. `return` is rejected. An `example` of it can only say
`fails`. C# writes `void` and Python `None`. SQL that gives rows cannot be the whole of it.

### Answers that may be null

A result with `?` in its name starts null. It must be set somewhere in the function, not on every path. `return null;` gives nothing.
Its requirements only apply to a value. The destination must be nullable. As a value the call must be followed by `Or(value)`, which is
used when the answer is null or the call fails, or by `HasValue()` in a test. `Or` is worked out only then. No other call or test may follow
directly. In an example, `null` can be an input and the expected answer. C# writes `int?` and Python `int | None`.

### Failures

`fail expr;` stops a function and gives the reason, which is text. It works only in a
function and nothing may follow it in its block. A broken requirement without a fallback is
also a failure. `intAmount : > 0 ? fail "Nothing to take"` gives its reason. Without one the reason
is `contract failed: intAmount > 0`. A reason is quoted text and covers the comparisons before it that
have none yet, so each comparison can have its own. It cannot be combined with a `?` or `???`
value for the same input. `??` still applies to a missing value. Matching an interface ignores reasons. A failure leaves every
function it passes through until a line handles it. Unhandled, it stops the program.

| Write | When something on the left fails |
| --- | --- |
| `intWalletWithdraw(500, intLeft)Failed(stringWhy) { }` | Runs the block. `stringWhy` is the reason, only inside the block |
| `intWalletWithdraw(500, intLeft)Failed() { }` | The same, without the reason |
| `printLine intWalletWithdraw(500)Or(0);` | The value is 0. The value in `Or` is only worked out then |

1. `Failed` follows a call on its own line, including a chain or a lambda after the call. It
   covers everything on the line before it. It also follows a line that creates a model with
   rules on its fields or sets a field with one. It cannot follow `Each`, `print` or any other `=`,
   except one that uses a library.
2. The destination keeps the value it had. One that is new on that line must be set on every
   path of the block, unless that path ends with `fail` or `return`, and cannot be read before that.
3. The block cannot be empty, because that would hide the failure.
4. `Failed` and `Or` are rejected after something that never fails. A call through an
   interface counts as one that can.
5. Only failures are handled. Dividing by 0, overflow, `Max` of an empty list, a range outside a
   list and other errors still stop the program.

`Or` may be followed by another call. On its own line its last place is the destination:
`intWalletWithdraw(500)Or(0, intLeft);`. After `|` it is `| Withdraw(500) | Or(0)`.
Both values have the same type. No function can be called `failed`.

In C# and Python a failure is an exception called `Failure`. Its message is the reason. It is an
`ArgumentException` in C# and a `ValueError` in Python, and those types by themselves are not handled.

### Where an answer goes

On its own line, the last place in a call says where the answer goes. Used inside
another line, everything in the parentheses goes in and the answer is the value.

| Write | The answer |
| --- | --- |
| `intWalletWithdraw(30, intLeft);` | goes into `intLeft` |
| `intWalletWithdraw(30, this);` | goes back into `intWallet` |
| `intWalletWithdraw(30, intX => printLine intX);` | is `intX` in the one thing the lambda runs |
| `printLine intWalletWithdraw(30);` | is printed |
| `intTotal = intWalletWithdraw(30) * 2;` | is used in the calculation |
| `if(intWalletWithdraw(30)Over(50)) { }` | is tested. A bool answer is a test by itself |

Calls chain: `intWalletWithdraw(30)Withdraw(20, intLeft);` runs the second on the
answer of the first. On a line of its own any call may also end with its destination, as in
`stringPageSplit(newLine, listStringRows)Split(" ", listStringWords);`. The next call then works on
that variable, and the line means the same as one line for each named answer. When one fails, those
before it are done. A last value that fits both an optional input and the answer is an error. In a chain, `this`
in the last place is the variable the line starts with, unless an earlier call named its answer: then name the last too. A function must be defined
above a line that chains or tests its answer.

`intLeft = intWalletWithdraw(30);` is rejected as a second way to name the answer. A
line that gives its answer nowhere is an error. `this` cannot be an input and the
destination of one call, unless both are the current item: give the item a name. The
lambda's name exists only inside the lambda, and hides an outer one with that name.

These actions give one answer: `Length At Has Keys Values ToJson Trim Upper Lower
Before After RemoveStart RemoveEnd StartsWith EndsWith Split Sum Max Or AtLeast AtMost Abs Sqrt Sin Cos Tan
Atan2 Floor Ceiling Round Where Every Any`. After a call, `Or` gives the value to use when it
[fails](#failures) or gives [nothing](#answers-that-may-be-null). `DivMod` gives two answers, `Int` and `ToDouble` may give null, and `FromJson` needs to know what to fill, so they need
named destinations. They may end a chain, and so may `Each`:
`listIntAWhere(Over(1))Each(Twice, listIntB);`. There, `this` as the destination is the list the line starts with.

`calculation | Action` uses the value on the left as if it had a name, so its type decides
which actions fit. `|` binds loosest of all: it takes the whole calculation. Several run from
left to right. Inputs go in brackets, and without inputs there are none. It works with
actions that give one answer and with functions. Its answer may be set with `=`. A name, `this`
or a call uses the action directly, so `intWallet | Abs` is rejected.

Functions cannot read globals, interact with Python, print or read input.
Within a function, define helpers before calling them. Direct recursion and
forward calls between function bodies are excluded. Cyclic imports fail.
Do not create cycles through dynamic dispatch. The checker does not prove
termination through interfaces.

An interface declares method signatures. A model may explicitly implement one
interface. Every required method must match in ordered types, comparisons and
defaults, including the result. Bounds that reference earlier inputs use
their spelled names. Interface types are input-only. Calling through an
interface selects the concrete model's method. A matching method name alone
does not opt a model in. The implicit receiver is a copy called `self`.
`self` exists only there. `modelSelf` and `this.field` for the receiver are rejected.

The action spelling uppercases only the first character of a declared function
name. Thus `estimate` becomes `Estimate`. A method keeps its declared name and
follows a dot: `timingPlan.minutes(...)`. In a chain, `.minutes(...)` is a method of the
answer, and a capitalized word without a dot is an action or function. In
`Each`, a method is its name alone: `listPetAllEach(label, printLine)`.
Each implementation enforces the matching requirements, including when called
through the generated C# record. The C# boundary rejects undefined enum values.

### Examples

`example price(200, 3) = 600;` states what a function must give.
`example pay(100, 500) fails;` states that the call must fail, by a requirement or `fail`.
Write them at the top level, usually below the function. The values are the
inputs in order, starting with the receiver, and trailing optional inputs may be
omitted. Values are number, string, bool or enum literals, or `null` for what may be missing. A double
matches when it is within one part in a billion of the expected value. Lists, models and methods
are not supported in examples.

Every check, compilation and interpreter run executes the examples first, in
imported files too. A mismatch is error `NL105`. Only a [failure](#failures)
satisfies `fails`. Overflow and other errors do not. Examples produce no target
code. `python compiler.py --examples file.nl` prints every example in that file
and exits with 1 if any failed.

## 4. Scope, control and state

Assignment updates the nearest visible matching variable or creates one in
the current block. `global` declares a program-scope slot. Functions cannot
access it. `owner::` reserves a distinct binding throughout a named loop
iteration or function call. Each invocation starts absent. The first write
supplies its value. A first change such as
`owner::intTotal(+5);` starts from zero or empty text, and a first `Add` from an
empty list. After a
conditional write, use `HasValue` or `Or` before reading. A stored zero exists.

`if(test) { } elseIf(test) { } else { }` does something. The first true branch wins.
A test always stands in the brackets of the `if`, with its normal name. For each enum subject compared to a literal member with `Equals`,
the chain must cover every declared member or end in an explicit `else`.
Only literal cases count toward coverage. A comparison between variables
does not itself start a coverage obligation. Independent `if` statements
are separate chains. An isolated literal test can use `else {}` to explicitly
ignore other members. Duplicate literal cases for the same subject fail
even with an `else`. These rules apply before execution, including in imports.

`if(test, value)ElseIf(test, value)Else(value)` picks a value and may stand wherever a
value may. `Else` is required. All values have one type, except that an int beside a
double becomes a double. Only the chosen value is worked out. A value may use what its
own test proved with `HasValue`. A value `if` cannot stand inside another's value.
After `)` the words are `ElseIf` and `Else`. After `}` they are `elseIf` and `else`.

A test that an earlier one in the same chain always covers is error `NL108`. This is
found for `Over`, `Under` and `Equals` with number literals on the same value, for the
same test written twice, for `(%15)Equals(0)` after `(%3)Equals(0)`, and through `and`
and `or`. Two earlier tests that only together cover a later one are not found.

A test can apply steps to its value first: `if(intAge(+2, *3, %5)Equals(0))`.
Steps run left to right, each on the result so far, so there is no operator
precedence between them: 1 becomes 3, then 9, then 4. A step is `+`, `-`, `*`, `/`
or `%` followed by a literal, a variable or a calculation in parentheses. The
variable itself does not change. `Equals`, `Not`, `Over` or `Under` follows and takes
one value. Without steps, write `if(intAgeEquals(5))`.
A literal `%` step that cannot change the result, as in `(%3, %5)`, is an error.

`and` and `or` join whole tests: `if(this(%3)Equals(0) and this(%5)Equals(0)) { }`. Each test starts from the
original values. Tests run left to right and stop once the answer is known. `and` and
`or` cannot be mixed in one condition; put one `if` inside another. `HasValue` joined with `and` proves its path for the later tests and the
block. Joined with `or` it proves nothing. Joined tests do not count toward enum
coverage. `&` and `|` are reserved and rejected.

`printLine value;` writes one value and ends the line. `print value;` writes the value
and stays on the line, so any other ending is printed as text: `print this; print ", ";`.
`printLine;` only ends the line. `print;` is rejected. The value can be any expression:
`printLine "Fizz";`, `print this;`, `printLine listIntA;`. Both are statements, also allowed
in `Each(printLine this)` and after `=>`. There is no `Print`
action. A nullable value must be proven with `HasValue` first.

As a statement, parentheses build a number or text from pieces.

| First item | Meaning | Example |
| --- | --- | --- |
| A value without a sign | Start fresh, replacing any earlier value | `stringLine("Total: ", +intTotal);` |
| `+` or `-`, existing variable | Change it | `intAge(-5);` subtracts 5 |
| `+` or `-`, new variable | Start from 0 or empty text | `intAge(-5);` gives -5 |
| `*`, `/` or `%` | Change it. The variable must already exist | `intTotal(*2);` |

`intAge(5);` and `intAge = 5;` are equivalent. To reset an existing variable to a
negative number, use `intAge = -5;`. A new variable belongs to the current block.
In text, `+` accepts text, numbers, bools and enum members, which become text. Ordinary
`+` does not convert, so `"Total: " + intTotal` is an error. Parentheses give the
contents of lists and models. `Add` appends to a list and does not work on numbers.

`loop(first, last) { ... }` counts upward and includes both ends. Both values
are read once, before the first pass. When `first` is greater than `last` there
are no passes. `this` is the current number. Name it with a third value,
`loop(1, 3, intRow)`, when a nested loop needs it or it owns `intRow::` values.
Assigning to the item does not change the count.

A variable that is set with `=`, steps, list contents or `Add` must also be used
somewhere in the same program or function. This catches misspelled names. The
answer of a call may be ignored, and so may text from `Read`.

Three things may be null: `null` itself, a plain nullable name that is unproven, and a call whose answer has a `?`. Each may only
be the whole value of `=` (not a call), a model's field, an optional input or `return`, when that place is nullable or optional and has
exactly the same type. The target is then possibly null.

A type before `?` is a plain type, an enum or a model. Lists, maps, interfaces and databases cannot be nullable, and neither can a
field that holds a model. `null` cannot be compared; `HasValue` asks.

`HasValue` proves a path usable in the true branch. A possible
null write, including replacement of a containing record, invalidates that proof.
Loop bodies must remain safe on subsequent iterations. `untilMax` tests before
each pass and runs at most the given count.

Within an item operation `this` denotes the innermost item. Otherwise a number receiver supplies it in a
function. Prefer explicit names for outer values. `this.intCents` reads a field of a model item.

`Each` is the only loop over a list. It takes one of these:

| Write | What it does |
| --- | --- |
| `listIntAEach() { }` | Runs the block for every item, as `this` |
| `listIntAEach(intPrice) { }` | The same, with a name for the item |
| `listIntAEach(printLine this + 1);` | Prints one value for every item. `Each(printLine)` prints the item |
| `listIntAEach(Twice, listIntB);` | Calls a function, or an action with one answer, on every item |
| `listIntAEach(this * 2, listIntB);` | Works out a value for every item |
| `listIntAEach(intP => intP * 2, listIntB);` | The same, with a name for the item |
| `listTeamAEach(this.listIntScoresEach(printLine));` | An `Each` in an `Each`, for a list inside every item. It has no block and no destination |
| `listIntAEach(intP => intTotal(+intP));` | Does one thing for every item |

A function or a lambda with a value needs a last place for its answers: a list, `this` for
the same list, `print` or `printLine`. All answers are worked out before a list is stored,
so a lambda that reads the same list sees the old values. A function is named by its
capitalized word, may take more inputs and may chain, as in `Each(Withdraw(5)Twice(), listIntB)`.
`this` is rejected inside a lambda and inside the inputs of a function here: use names. When
every value is itself a list of the destination's type, the lists are joined:
`listTeamAEach(this.listIntScores, listIntAll);`. A list has no fields, so `listTeamA.listIntScores` is rejected.

`Where`, `Every` and `Any` start with a test for one item, with `this` as the item:

| Write | Passes when |
| --- | --- |
| `Where(Over(10))` | the item is over 10. Any test that fits the item, but only one |
| `Where(IsAdult)`, `Where(Length()Over(3))` | the function gives true, or its answer passes the test |
| `Where(thisOver(10) and thisUnder(50))` | the joined tests hold |
| `Where(this.intAgeOver(8))`, `Where(isOld)` | a field passes, or a model's own function gives true |
| `Where(petOne => petOne.intAgeOver(8))` | the same, with a name for the item |

`Every` and `Any` stop at the first item that decides the answer. `Where` tests all of them.

Every form may start with a range: `Each(first, last, step, ...)`, as in
`Each(end, 0, -1) { }` or `Each(1, 3, 1, printLine);`. Positions count from 0 and both ends
are included. `end` and -1 are the last item. A step of 0 or a position outside the list is
an error, except that an empty list has no passes. The range applies to that line only.
With `this` as the destination, items outside the range keep their value. With a new list,
only the visited items are in it.

In a block, a variable first set inside belongs to the block. Set it before the loop to
keep it. `For` and `ForUpdate` are gone, and using them names `Each` instead.

## 5. Targets and diagnostics

The interpreter, generated Python and generated C# share the portable core.
Use local sibling modules for portable imports. Python libraries, named Python
arguments, `pyName` objects and callback handlers are extensions for interpreted
or Python-only programs. Handlers can see globals and top-level Python objects.
.NET is an extension for C#-only programs. A `using` whose name starts with a capital brings
in a .NET namespace, and needs `target csharp;` alone. `from System.IO using File as Disk;` brings
in one type. These rules hold:

- A name that starts with a capital is a .NET type. `Type(...)` makes one, `Type.Name` uses what
  belongs to the type, and `.Name` goes on from an answer. A `string` variable, and `this` when it is
  text, also take `.Name`. An NL action comes first, so `stringA.Length()` is NL's.
- The checker knows each name, its inputs and its answer from the installed .NET. It picks the form
  that fits the values best.
- `long`, `short`, `byte` and unsigned numbers become `int`, and stop when they do not fit. `float`
  and `decimal` become `double`, and `char` becomes `string`. Arrays and sequences of `string`,
  `int`, `double` and `bool` become lists. A `Task` is waited for. Everything else is an object.
- `netName` holds an object, and only that type of object or one made from it. It lives in the block
  that sets it first.
- An answer that .NET marks as possibly null goes into a `?` name or takes `Or(...)`. An object that
  turns out to be null is a failure.
- `Failed` and `Or` after a library call handle whatever stops that line, in Python too.
- Functions stay pure, so they cannot use libraries. Libraries and models cannot share a C# name.
- Not there: types in `< >`, events, `ref` and `out` inputs, operators on objects, lists of objects,
  packages from NuGet, and .NET names in WinUI windows.

### Private functions

`private function f(...)` can only be used where it is written: by the functions of the same model or database, or at the
top level by its own file, whose other functions may still need it after an import. Every other function is public, and `public` and `protected`
are rejected. A function that an interface needs cannot be private, and fields cannot be private. Python modules of a project start its
name with `_`. A C# library makes it `internal`, or leaves the method out of the record.

### Databases

`database book { }` holds SQLite SQL and needs `target python;` alone. Its text up to the first function makes the
tables, and runs each time the file is opened. A function holds one piece of SQL, or statements as in a model. These rules hold:

- `bookMain("file.db")` names the file; the first use opens it. Variables with the same file share one connection.
  Foreign keys are checked. A function that is not in the database may take one as its first input.
- Between statements, `self.sql(name) { }` runs one piece of SQL. `:x` in it is any variable that exists there, also an empty one.
  `self.sql() { }` is for SQL that gives no rows. `Failed` may follow the `}`. A block that starts with a NameLang name or word holds statements.
- `:name` is an input or, with a dot, a field of an input. Every input is used. A list or map of plain values goes in as JSON, a bool as
  1 or 0 and an enum as its member. Inputs have no requirements or defaults when the function is one piece of SQL.
- A result whose type is not defined in the file makes that type: `listRevisionAll` makes `revision`, with a field for each column.
  A plain column has the type of its table's column and `?` unless that is `NOT NULL` or a key, or comes from the far side of an
  outer join. `INT`, `TEXT`, `REAL` and `BOOL` columns have a type, and so has a column declared with the name of an enum. Any
  other column needs a typed name, as in `COUNT(*) AS intTotal` or `MAX(size) AS double?Biggest`, which also overrides a table. The type is
  enforced when a row is read. Every use of one name must give the same fields, in any order.
- `row` is a type for what one `SELECT` gives: `rowLast`, `row?Last` or `listRowTools`, in `self.sql(...)`. Names for its items take the same type from
  the line they are in. It cannot be an input, an answer or a field, and no type can be called `row` in a file with a database.
- `self.sql(tool?Found)`, `self.sql(row?Last)` and `self.sql(int?Count)` take one row or none. More than one fails. A field of such a
  name can only be read after `HasValue`. - Rows fill the last name: a model by the [JSON](#json) rules, one plain value, or a list of either. Not a list
  needs exactly one row. A statement without rows answers with how many rows it changed, as an int, or with nothing for `null`.
- The checker makes the tables twice in an empty database and tries every statement on them. Column types are
  only checked when a row is read.
- `bookMainTogether { }` is one transaction. It is kept when the block ends or returns, and undone when a failure leaves
  it. One inside another can be undone by itself. Other threads wait for it.
- Any use of a database can fail, so `Failed` and `Or` are allowed, also after the block of `Together`.
- `close`, `together`, `sql` and `copy` cannot be names of its functions. The Python class has the first two.

The generated Python reads the SQL from `book.sql` beside it, which the compiler writes. It refuses to replace a
file with that name that it did not write.

`listXAt(place)` copies the item at a place, from 0. `end` is the last item. Any other place
stops the program, as an overflow does.

`stringXSplit(separator, listStringOut)` cuts text at every separator and keeps empty pieces. An
empty separator stops the program. `newLine` cuts at `\r\n`, `\n` and `\r`, and an end of line at the
very end starts no new line. Without a separator, `Split(, listStringOut)` or `Split()`, it gives the
Unicode code points. An empty text gives an empty list. On a `listString` it cuts every item and
gives one list. `newLine` has no other use.

`python nl.py build folder` builds a folder with a `project.nl` that holds one line,
`target python;`. Each `.nl` file of definitions becomes a module beside the copied files.
The functions of a model or a database are methods of its class. Functions, fields and methods get lowercase names with `_`, models and enums a capital, and enum
members capitals with their NL name as value. A member is also a Python string. A name Python or the file already uses gets a `_`
at its end. A `.nl` file may use another in the same folder, which becomes an import. The functions all
of them need are written to `nl_helpers.py` in that folder. A `.py` file or folder beside a `.nl` file is found before an installed library.

`python compiler.py --library file.nl Out.g.cs --namespace Shop.Logic` writes C# for other
code to call. A type `move` becomes `Move`. A field loses its type, so `doubleSpeed` becomes
`Speed`, unless two fields would then share a name. Model functions become methods.
Every call copies the models and lists it is given, so it never changes the caller's.
[WinUI windows](winui.md) are a C# extension with their own grammar and generated
host. Rust and Angular are not implemented.

The JSON check reports the first error. Exit 0 indicates success and exit 1
indicates failure. Invalid command syntax is a separate usage error.

| Code | Meaning |
| --- | --- |
| NL001 | I/O failure |
| NL100 | General language error |
| NL101 | Ambiguous action suffix |
| NL102 | Missing enum cases without an explicit fallback |
| NL103 | Repeated literal enum case |
| NL104 | Missing or mismatched interface implementation |
| NL105 | An example did not give the stated result |
| NL106 | A variable is set but never used |
| NL107 | A function may finish without setting its result |
| NL108 | A test that an earlier one always covers |
| NL201 | Window declaration or control binding error |

Token-backed diagnostics report a one-based line and column and token length
in Unicode code points. Parser errors in imports retain their originating module.
Some general errors have the line of their statement and lack a span.
Unknown locations are null. Runtime
exceptions are separate. The checker does not build generated host code.
