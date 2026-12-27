# NameLang by example

Every case the language has, with a small program and what it shows. The tests run
each program here and compare the output, so these pages match what works today.

A block marked `error:` is rejected before it runs. A block marked `stops:` starts,
then stops at that line. Generated C# and Python stop at the same place, but may word it
differently. For the exact rules, see [semantics](../specification/semantics.md).

**Contents:**
[Names](#1-how-to-read-a-name) ·
[Printing](#2-printing) ·
[Comments](#3-comments) ·
[Variables](#4-variables) ·
[Numbers](#5-numbers) ·
[Text](#6-text) ·
[Empty values](#7-values-that-may-be-empty) ·
[Tests](#8-tests) ·
[if](#9-if-do-something) ·
[if for a value](#10-if-pick-a-value) ·
[Loops](#11-loops) ·
[Lists](#12-lists) ·
[Maps](#13-maps) ·
[Functions](#14-functions) ·
[Answers](#15-where-an-answer-goes) ·
[Requirements](#16-requirements-and-defaults) ·
[Failures](#17-when-something-fails) ·
[Checked examples](#18-checked-examples) ·
[Enums](#19-enums) ·
[Models](#20-models) ·
[Interfaces](#21-interfaces) ·
[Scope](#22-where-a-variable-lives) ·
[Other files](#23-other-files) ·
[.NET](#24-net) ·
[Python only](#25-python-only) ·
[Projects](#26-projects) ·
[Not there yet](#27-not-there-yet)

## 1. How to read a name

A name is a type, then what it is, then what to do with it.

| Name | Type | What it is | What to do |
| --- | --- | --- | --- |
| `intAge` | `int` | `Age` | |
| `intAgeOver(17)` | `int` | `Age` | `Over`: is it over 17? |
| `listIntPricesSum()` | `listInt` | `Prices` | `Sum`: add them up |
| `intWalletWithdraw(30)` | `int` | `Wallet` | `Withdraw`: a function you wrote |

```nl
intAge = 30;
listIntPrices(5, 12, 20);
printLine intAge;
printLine listIntPricesSum();
```

```text
30
37
```

If a name could be split in two ways, NameLang asks instead of guessing. Here it could be
`Unit` + `PriceAdd`, or `UnitPrice` + `Add`:

```nl
function priceAdd(intPrice, intExtra, intOut) { intOut = intPrice + intExtra; }
intUnit = 10;
intUnitPriceAdd(5, intTotal);
printLine intTotal;
```

```text
error: line 3: NL101 ambiguous name 'intUnitPriceAdd': intUnitPrice(+...) or intUnit.PriceAdd
```

Put a dot where the action starts.

```nl
function priceAdd(intPrice, intExtra, intOut) { intOut = intPrice + intExtra; }
intUnit = 10;
intUnit.PriceAdd(5, intTotal);
printLine intTotal;
```

```text
15
```

Your own functions can't take the name of a built-in action.

```nl
function sum(intA, intB, intOut) { intOut = intA + intB; }
```

```text
error: line 1: 'sum' is already an action
```

In VS Code you don't type the type. Type `Names` and choose `listStringNames`. For a new
name, type `Scores` and choose the type it should have.

## 2. Printing

`printLine` shows one value and ends the line.

```nl
printLine "Hello";
printLine 42;
printLine 2 + 3;
intAge = 30;
printLine intAge;
```

```text
Hello
42
5
30
```

`print` stays on the same line, so you choose what comes next.

```nl
print "a";
print ", ";
print "b";
printLine;
printLine "next line";
```

```text
a, b
next line
```

`printLine;` alone ends the line. `print;` alone would do nothing.

```nl
print;
```

```text
error: line 1: print needs a value, as in print "hello";
```

## 3. Comments

```nl
// to the end of the line
/* over
   several lines */
printLine /* or in the middle */ 1;
```

```text
1
```

## 4. Variables

A variable starts with a type. Without a value it starts at zero, empty text, `false` or
an empty list.

```nl
intCount;
doubleSize;
stringName;
boolDone;
listIntPrices;
printLine intCount;
printLine doubleSize;
printLine stringName;
printLine boolDone;
printLine listIntPrices;
```

```text
0
0

false
[]
```

Set it with `=`. For numbers and text, brackets do the same.

```nl
intAge = 5;
intHeight(120);
doublePrice = 2.5;
doubleTiny = 1e-7;
stringName = "Ann";
boolMember = true;
printLine intAge;
printLine intHeight;
printLine doublePrice;
printLine doubleTiny;
printLine stringName;
printLine boolMember;
```

```text
5
120
2.5
1e-7
Ann
true
```

A bool is only set with `=`.

```nl
boolMember(true);
```

```text
error: line 1: set a bool with =, as in boolMember = true;
```

The type never changes.

```nl
intAge = "five";
```

```text
error: line 1: intAge cannot hold a string
```

A variable you set must be used. This catches misspelled names.

```nl
intTotal = 5;
intTotl = 6;
printLine intTotal;
```

```text
error: line 2: intTotl is set but never used; did you mean intTotal?
```

```nl
printLine intMissing;
```

```text
error: line 1: intMissing does not exist here
```

## 5. Numbers

`int` is a whole number. `double` can have a fraction.

```nl
printLine 2 + 3 * 4;
printLine (2 + 3) * 4;
printLine 7 - 10;
printLine 30 / 3;
printLine 30 % 3;
printLine 7 / 2;
printLine 7 % 2;
printLine -7 / 2;
printLine -7 % 2;
```

```text
14
20
-3
10
0
3.5
1
-3.5
1
```

`/` divides and keeps the fraction. `%` gives what is left over.

```nl
printLine 5.0 / 2;
printLine 0.1 + 0.2;
printLine 7.5 % 2;
printLine 4.0;
printLine pi;
```

```text
2.5
0.30000000000000004
1.5
4
3.141592653589793
```

### Changing a number

Brackets that start with a sign change the number. Steps run left to right.

```nl
intTotal = 10;
intTotal(+5);
printLine intTotal;
intTotal(-3, *2);
printLine intTotal;
intTotal(%7);
printLine intTotal;
intExtra = 4;
intTotal(+intExtra, *(intExtra - 1));
printLine intTotal;
```

```text
15
24
3
21
```

A calculation inside a step needs its own brackets, as in `*(intExtra - 1)`.

Brackets that start without a sign start fresh.

```nl
intTotal = 10;
intTotal(1, +2, *3);
printLine intTotal;
```

```text
9
```

A new number can start with `+` or `-`, from zero.

```nl
intDebt(-5);
printLine intDebt;
```

```text
-5
```

```nl
intTotal(*2);
printLine intTotal;
```

```text
error: line 1: intTotal has no value for * yet
```

### Mixing int and double

An int can go into a double. A double never becomes an int by itself.

```nl
doubleSide = 3;
doubleSide(*1.5);
printLine doubleSide;
```

```text
4.5
```

```nl
intSide = 1.5;
printLine intSide;
```

```text
error: line 1: intSide cannot hold a fraction; say how to round, as in doubleSize / 2 | Round, or use Floor or Ceiling
```

### Rounding with |

`|` sends a whole calculation into an action. Read it from left to right.

```nl
intPrice = 995;
intSale = intPrice * 90 / 100 | Round;
printLine intSale;
printLine intPrice * 90 / 100;
printLine intPrice * 90 / 100 | Floor;
printLine intPrice * 90 / 100 | Ceiling;
```

```text
896
895.5
895
896
```

A division can give a fraction, so an int needs to know how to round. This is an error
even when the answer happens to be whole.

```nl
intHalf = 7 / 2;
printLine intHalf;
```

```text
error: line 1: intHalf cannot hold a fraction; say how to round, as in doubleSize / 2 | Round, or use Floor or Ceiling
```

```nl
intTotal = 7;
intTotal(/2);
printLine intTotal;
```

```text
error: line 2: / can give a fraction, so say how to round: intTotal = intTotal / ... | Round;
```

```nl
intTotal = 7;
intTotal = intTotal / 2 | Round;
printLine intTotal;
```

```text
4
```

A double keeps the fraction.

```nl
doubleHalf = 5 / 2;
printLine doubleHalf;
```

```text
2.5
```

`|` works with every action that gives an answer, and with your own functions. Put one
after another. Inputs go in brackets.

```nl
function withdraw(intBalance, intAmount, intResult) { intResult = intBalance - intAmount; }
intTotal = 7;
printLine intTotal / 2 | Ceiling | Withdraw(1);
printLine intTotal - 20 | AtLeast(0);
printLine "Ann" + " Lee" | Length;
```

```text
3
0
7
```

`|` takes everything on its left. To go on calculating, use brackets.

```nl
intTotal = 7;
printLine (intTotal / 2 | Floor) * 10;
```

```text
30
```

```nl
intTotal = 7;
printLine intTotal / 2 | Floor * 10;
```

```text
error: line 2: | takes everything on its left; to go on calculating, put brackets around it, as in (... | Floor) * ...
```

It works anywhere a value can go.

```nl
listIntPrices(3, 5);
listIntPricesEach(intPrice => intPrice / 2 | Round, printLine);
intLimit = 3;
if(intLimitOver(5 / 2 | Floor)) { printLine "over"; }
```

```text
2
3
over
```

A name doesn't need `|`. Use the action directly.

```nl
doublePrice = 2.5;
printLine doublePrice | Round;
```

```text
error: line 2: | is for calculations; doublePrice can use Round directly, as in doublePriceRound()
```

```nl
doublePrice = 2.5;
printLine doublePriceRound();
```

```text
3
```

### Number actions

For every number:

```nl
intTemperature = -7;
printLine intTemperatureAbs();
printLine intTemperatureAtLeast(0);
printLine intTemperatureAtMost(-10);
doubleDepth = -2.5;
printLine doubleDepthAbs();
printLine doubleDepthAtLeast(1);
printLine doubleDepthAtMost(1);
```

```text
7
0
-10
2.5
1
-2.5
```

For ints, `DivMod` divides into a whole number and what is left.

```nl
intSeconds = 3725;
intSecondsDivMod(60, intMinutes, intLeft);
printLine intMinutes;
printLine intLeft;
```

```text
62
5
```

`Round` with a number keeps that many decimals, from 1 to 10. Its answer is a double. It rounds the
digits you see, and halves go up:

```nl
doublePrice = 2.675;
printLine doublePriceRound(2);
printLine doublePriceRound(1);
doublePriceRound(2, doubleShort);
printLine doubleShort;
printLine 10 / 3 | Round(3);
listDoublePrices(1.005, 4, -2.675);
listDoublePricesEach(Round(2), printLine);
```

```text
2.68
2.7
2.68
3.333
1.01
4
-2.67
```

```nl
doublePrice = 2.675;
printLine doublePriceRound(0);
```

```text
error: line 2: write how many decimals as a number from 1 to 10, as in Round(2); leave it out for a whole number
```

```nl
doublePrice = 2.675;
intPlaces = 2;
printLine doublePriceRound(intPlaces);
```

```text
error: line 3: write how many decimals as a number from 1 to 10, as in Round(2); leave it out for a whole number
```

For doubles, `Round`, `Floor` and `Ceiling` without a number give an int. `Round` sends halves up.

```nl
doublePrice = 2.5;
printLine doublePriceRound();
printLine doublePriceFloor();
printLine doublePriceCeiling();
doublePrice = -2.5;
printLine doublePriceRound();
printLine doublePriceFloor();
printLine doublePriceCeiling();
```

```text
3
2
3
-2
-3
-2
```

`Sqrt` is the square root. Angles are in radians.

```nl
doubleArea = 16;
printLine doubleAreaSqrt();
doubleAngle = 0;
printLine doubleAngleSin();
printLine doubleAngleCos();
printLine doubleAngleTan();
doubleY = 0;
printLine doubleYAtan2(1);
```

```text
4
0
1
0
0
```

### When a number goes wrong

```nl
printLine 5 / 0;
```

```text
error: line 1: cannot divide by 0
```

```nl
intBy = 0;
printLine 5 / intBy;
```

```text
stops: line 2: cannot divide by 0
```

```nl
intBig = 2147483647;
intBig(+1);
printLine intBig;
```

```text
stops: line 2: int overflow: 2147483648
```

```nl
doubleArea = -1;
printLine doubleAreaSqrt();
```

```text
stops: line 2: cannot take the square root of a negative number
```

```nl
intTotal = 100;
intTotal(%3, %5);
printLine intTotal;
```

```text
error: line 2: each step uses the last result, so %5 changes nothing after %3; test each one: this(%3)Equals(0) and this(%5)Equals(0)
```

## 6. Text

```nl
stringFirst = "Ann";
stringBoth = stringFirst + " Lee";
printLine stringBoth;
stringBoth(+"!");
printLine stringBoth;
printLine stringBothLength();
```

```text
Ann Lee
Ann Lee!
8
```

Text with a `"` in it goes between single quotes. That is the only use for them:

```nl
printLine 'She said "hi"';
```

```text
She said "hi"
```

```nl
printLine 'hi';
```

```text
error: line 1: write "hi"; single quotes are only for text with a " in it
```

### Tidying text

| Write | The answer |
| --- | --- |
| `stringRowTrim()` | without the spaces and line ends around it |
| `stringRowUpper()`, `stringRowLower()` | in capitals, or in small letters |
| `stringRowRemoveStart("(")` | without `(` at the start. The same text when there is none |
| `stringRowRemoveEnd(")")` | without `)` at the end. The same text when there is none |
| `stringRowBefore(":")` | what comes before the first `:` |
| `stringRowAfter(":")` | what comes after the first `:` |

```nl
stringRow = "  (Tool: T12)  ";
printLine stringRowTrim();
printLine stringRowUpper()Trim();
printLine stringRowLower()Trim();
stringRowTrim()RemoveStart("(")RemoveEnd(")", stringNote);
printLine stringNote;
printLine stringNoteRemoveStart("%");
```

```text
(Tool: T12)
(TOOL: T12)
(tool: t12)
Tool: T12
Tool: T12
```

```nl
stringNote = "Tool: T12: new";
stringNoteBefore(":", stringKey);
stringNoteAfter(":")Trim(stringValue);
printLine stringKey;
printLine stringValue;
```

```text
Tool
T12: new
```

When the text isn't there, `Before` and `After` [fail](#17-when-something-fails). `Or` says what to use then:

```nl
stringRow = "G1 X5";
printLine stringRowBefore(";")Or(stringRow);
printLine stringRowAfter(";")Or("no note");
stringNote = "";
stringRowAfter(";", stringNote)Failed(stringWhy) { printLine stringWhy; }
printLine stringNoteLength();
```

```text
G1 X5
no note
there is no ";" in the text
0
```

```nl
stringRow = "G1 X5";
printLine stringRowBefore(";");
```

```text
stops: line 2: there is no ";" in the text
```

They give a new text. To change the text itself, send the answer back with `this`:

```nl
stringName = " Ann ";
stringNameTrim(this);
printLine stringNameLength();
```

```text
3
```

A letter that has no single capital stays as it is:

```nl
stringSize = "maß";
if(stringSizeUpper()Equals("MAß")) { printLine "the last letter stays"; }
```

```text
the last letter stays
```

### What is in the text?

`StartsWith`, `EndsWith` and `Has` are true or false. Capitals count:

```nl
stringRow = "G1 X5 ;move";
if(stringRowStartsWith("G1")) { printLine "a straight line"; }
if(stringRowHas(";") and stringRowEndsWith("move")) { printLine "has a note"; }
printLine stringRowHas("x5");
printLine stringRowLower()Has("x5");
stringRowHas("Z", boolDown);
printLine boolDown;
```

```text
a straight line
has a note
false
true
false
```

They work for every item of a list too:

```nl
listStringRows(" G0 X1", "(start)", "G1 X5 ");
listStringRowsEach(Trim, this);
listStringRowsWhere(StartsWith("G"), listStringMoves);
printLine listStringMoves;
printLine listStringRowsAny(Has("start"));
listStringMovesEach(Lower, printLine);
```

```text
[G0 X1, G1 X5]
true
g0 x1
g1 x5
```

Only text has them:

```nl
intCount = 5;
printLine intCountTrim();
```

```text
error: line 2: an int has no Trim
```

```nl
stringRow = "G1 X5";
printLine stringRowContains("G1");
```

```text
error: line 2: write Has instead of Contains
```

To cut text into pieces, use [Split](#a-list-from-text).

### Numbers in text, and text to numbers

To put a number in text, add it as a step. The first piece starts the text.

```nl
intTotal = 42;
doublePrice = 2.5;
boolPaid = true;
stringLine("Total: ", +intTotal, +" at ", +doublePrice, +", paid: ", +boolPaid);
printLine stringLine;
```

```text
Total: 42 at 2.5, paid: true
```

```nl
intTotal = 42;
printLine "Total: " + intTotal;
```

```text
error: line 2: to put a number in text, write it as a step: stringName("Total: ", +intTotal);
```

Text becomes a number with `Int` or `ToDouble`. The text may not be a number, so the
answer may be empty. See [empty values](#7-values-that-may-be-empty).

```nl
stringAge = "42";
stringAgeInt(int?Age);
printLine int?AgeOr(0);
stringAge = "old";
stringAgeInt(int?Age);
printLine int?AgeOr(0);
stringSize = "2.5";
stringSizeToDouble(double?Size);
printLine double?SizeOr(0);
```

```text
42
0
2.5
```

`Read` waits for someone to type. The text in the brackets is shown first.

```nl input=Ann,42
stringNameRead("Name? ");
printLine stringName;
stringAgeRead();
printLine stringAge;
```

```text
Name? Ann
42
```

## 7. Values that may be empty

A `?` after the type means the value may be empty. It starts empty.

```nl
int?Age;
if(int?AgeHasValue()) { printLine int?Age; } else { printLine "no age"; }
int?Age = 30;
if(int?AgeHasValue()) { printLine int?Age; } else { printLine "no age"; }
```

```text
no age
30
```

`Or` gives a value to use when it is empty.

```nl
string?Name;
printLine string?NameOr("Guest");
string?NameOr("Guest", stringShown);
printLine stringShown;
```

```text
Guest
Guest
```

You can't use the value until you have checked it.

```nl
int?Age;
printLine int?Age;
```

```text
error: line 2: int?Age may be null; check HasValue or use Or
```

It can go on unchecked into another place that may be empty, with the same type:

```nl
model pet { stringName; int?Age; }
int?Age;
petRex("Rex", int?Age);
printLine petRex;
int?Other = petRex.int?Age;
printLine int?OtherOr(0);
```

```text
Pet(Name=Rex, Age=null)
0
```

A place without a `?` can't take it:

```nl
int?Age;
intOther = int?Age;
printLine intOther;
```

```text
error: line 2: int?Age may be null; check HasValue or use Or
```

To make it empty again, write `null`. Only a name with a `?` can be empty:

```nl
int?Age = 30;
int?Age = null;
printLine int?AgeOr(0);
```

```text
0
```

```nl
intAge = 30;
intAge = null;
printLine intAge;
```

```text
error: line 2: intAge always has a value; write int?Age if it may be missing
```

`null` is only for that. To ask whether there is a value, use `HasValue`:

```nl
int?Age;
if(int?AgeEquals(null)) { printLine "no age"; }
```

```text
error: line 2: null only goes where a value may be missing, as in int?Age = null; to ask whether there is one, use HasValue
```

A model of your own can have the `?` too. Its fields can be used after the check:

```nl
model pet { stringName; }
pet?Mine;
if(pet?MineHasValue()) { printLine pet?Mine.stringName; } else { printLine "no pet"; }
pet?Mine("Rex");
if(pet?MineHasValue()) { printLine pet?Mine.stringName; }
```

```text
no pet
Rex
```

```nl
model pet { stringName; }
pet?Mine;
printLine pet?Mine.stringName;
```

```text
error: line 3: pet?Mine may hold nothing; check pet?MineHasValue() before using stringName
```

A field that holds a model can't have a `?` yet:

```nl
model pet { stringName; }
model person { stringName; pet?Mine; }
```

```text
error: line 2: a field cannot hold a model that may be missing
```

After `and`, a check with `HasValue` counts for the rest of the test.

```nl
int?Age = 30;
if(int?AgeHasValue() and int?AgeOver(17)) { printLine "adult"; }
```

```text
adult
```

After `or` it doesn't, because the value may still be empty.

```nl
int?Age = 30;
if(int?AgeHasValue() or int?AgeOver(17)) { printLine "adult"; }
```

```text
error: line 2: int?Age may be null; check HasValue or use Or
```

## 8. Tests

A test is true or false.

| Test | True when |
| --- | --- |
| `intAgeOver(17)` | it is more than 17 |
| `intAgeUnder(18)` | it is less than 18 |
| `intAgeEquals(18)` | it is exactly 18 |
| `intAgeNot(18)` | it is anything but 18 |
| `intAgeWithin(13, 19)` | it is from 13 up to 19, and both count |
| `doubleSizeNear(4.5, 0.01)` | it is 4.5, plus or minus 0.01 |
| `int?AgeHasValue()` | it isn't empty |
| `boolMember` | it is true |
| `boolMemberEquals(false)` | it is false |
| `intAgeIsAdult()` | your own function says so |

```nl
function isAdult(intYears, boolOut) { boolOut = intYearsOver(17); }
intAge = 18;
if(intAgeOver(17)) { printLine "over 17"; }
if(intAgeUnder(18)) { printLine "under 18"; } else { printLine "18 or more"; }
if(intAgeEquals(18)) { printLine "exactly 18"; }
if(intAgeIsAdult()) { printLine "adult"; }
stringName = "Ann";
if(stringNameEquals("Ann")) { printLine "hello Ann"; }
boolMember = false;
if(boolMember) { printLine "member"; }
if(boolMemberEquals(false)) { printLine "not a member"; }
```

```text
over 17
18 or more
exactly 18
adult
hello Ann
not a member
```

`Over(17)` means 18 or more for a whole number, so there is no "at least" test.

### Not equal

`Not` is the opposite of `Equals`, for whole numbers, text, enums, lists and models:

```nl
enum size { Small, Medium, Large }
stringName = "Ann";
sizeShirt = size.Small;
intAge = 7;
if(stringNameNot("")) { printLine "there is a name"; }
if(sizeShirtNot(size.Large)) { printLine "fits in the box"; }
if(intAge(%2)Not(0) and intAgeNot(9)) { printLine "odd, and not 9"; }
if(stringNameLength()Not(4)) { printLine "not 4 letters"; }
listStringRows("a", "", "b");
listStringRowsWhere(Not(""), listStringFull);
printLine listStringFull;
```

```text
there is a name
fits in the box
odd, and not 9
not 4 letters
[a, b]
```

A bool is already a test. Its opposite stays `Equals(false)`:

```nl
boolMember = false;
if(boolMemberNot(true)) { printLine "not a member"; }
```

```text
error: line 2: a bool is already a test, so write boolMemberEquals(false)
```

```nl
boolMember = false;
if(boolMemberEquals(false)) { printLine "not a member"; }
```

```text
not a member
```

A double is rarely exact, so `Not` is refused for the same reason as `Equals`:

```nl
doubleSum = 0.1 + 0.2;
if(doubleSumNot(0.3)) { printLine "other"; }
```

```text
error: line 2: a double is rarely exact, so use Near(value, 0.001), Over or Under
```

### Within a range

`Within(low, high)` is true from the first value up to the second. Both ends count.

```nl
listIntAges(12, 13, 19, 20);
listIntAgesEach() { if(thisWithin(13, 19)) { printLine this; } }
doubleSize = 2.5;
if(doubleSizeWithin(2, 3)) { printLine "fits"; }
if(doubleSize(*2)Within(2, 3)) { printLine "fits twice"; } else { printLine "too big twice"; }
```

```text
13
19
fits
too big twice
```

```nl
intAge = 15;
if(intAgeWithin(19, 13)) { printLine "teenager"; }
```

```text
error: line 2: Within takes the lower value first, as in Within(13, 19)
```

A narrower range after a wider one is never reached.

```nl
intAge = 15;
if(intAgeWithin(0, 19)) { printLine "young"; }
elseIf(intAgeWithin(13, 19)) { printLine "teenager"; }
```

```text
error: line 3: this test is never reached, because the test on line 2 above it already covers it; put the narrower test first
```

### Doubles use Near

`Near(value, difference)` is the first value, plus or minus the second. A double is rarely
exact: `0.1 + 0.2` isn't quite `0.3`.

```nl
doubleSum = 0.1 + 0.2;
if(doubleSumNear(0.3, 0.0001)) { printLine "close enough"; }
```

```text
close enough
```

```nl
doubleSum = 0.1 + 0.2;
if(doubleSumEquals(0.3)) { printLine "equal"; }
```

```text
error: line 2: a double is rarely exact, so use Near(value, 0.001), Over or Under
```

`Near` and `Within` are different questions. `Near(0, 0.005)` goes both ways from 0.
`Within(0, 0.005)` starts at 0.

```nl
doubleTurn = -0.003;
if(doubleTurnNear(0, 0.005)) { printLine "near 0"; }
if(doubleTurnWithin(0, 0.005)) { printLine "within"; } else { printLine "not within"; }
```

```text
near 0
not within
```

### Testing a calculation

Put steps before the test. The variable itself doesn't change.

```nl
intAge = 10;
if(intAge(%2)Equals(0)) { printLine "even"; }
if(intAge(+5, *2)Over(29)) { printLine "more than 29"; }
if(intAge(-3)Under(8)) { printLine "less than 8"; }
printLine intAge;
```

```text
even
more than 29
less than 8
10
```

### Joining tests

`and` needs both. `or` needs one of them.

```nl
intAge = 30;
if(intAgeOver(17) and intAgeUnder(65)) { printLine "working age"; }
if(intAgeUnder(5) or intAgeOver(64)) { printLine "free ticket"; } else { printLine "pays"; }
```

```text
working age
pays
```

Don't mix them in one test. Put one `if` inside another.

```nl
intAge = 30;
if(intAgeOver(17) and intAgeUnder(65) or intAgeEquals(5)) { printLine intAge; }
```

```text
error: line 2: do not mix 'and' with 'or' in one test; put one if inside another
```

### Keeping the result of a test

```nl
intAge = 30;
boolAdult = intAgeOver(17);
boolWorking = intAgeOver(17) and intAgeUnder(65);
printLine boolAdult;
if(boolWorking) { printLine "working age"; }
```

```text
true
working age
```

## 9. if: do something

With a `{ }` block, an `if` does something.

```nl
intAge = 30;
if(intAgeOver(17)) { printLine "adult"; }
```

```text
adult
```

```nl
intAge = 10;
if(intAgeOver(17)) {
    printLine "adult";
} else {
    printLine "child";
}
```

```text
child
```

The first test that is true wins.

```nl
intAge = 18;
if(intAgeOver(64)) { printLine "senior"; }
elseIf(intAgeOver(17)) { printLine "adult"; }
elseIf(intAgeOver(12)) { printLine "teenager"; }
else { printLine "child"; }
```

```text
adult
```

One `if` can hold another.

```nl
intAge = 30;
boolMember = true;
if(intAgeOver(17)) {
    if(boolMember) { printLine "adult member"; }
}
```

```text
adult member
```

### Tests that can never be reached

Everyone over 21 is also over 17, so the second test would never get a turn.

```nl
intAge = 30;
if(intAgeOver(17)) { printLine "adult"; }
elseIf(intAgeOver(21)) { printLine "old timer"; }
```

```text
error: line 3: this test is never reached, because intAgeOver(17) above it already covers it; put the narrower test first
```

The same goes for FizzBuzz: anything that divides by 15 also divides by 3.

```nl
loop(1, 15) {
    if(this(%3)Equals(0)) { printLine "Fizz"; }
    elseIf(this(%15)Equals(0)) { printLine "FizzBuzz"; }
}
```

```text
error: line 3: this test is never reached, because the test on line 2 above it already covers it; put the narrower test first
```

```nl
loop(1, 15) {
    if(this(%15)Equals(0)) { printLine "FizzBuzz"; }
    elseIf(this(%3)Equals(0)) { printLine "Fizz"; }
    elseIf(this(%5)Equals(0)) { printLine "Buzz"; }
    else { printLine this; }
}
```

```text
1
2
Fizz
4
Buzz
Fizz
7
8
Fizz
Buzz
11
Fizz
13
14
FizzBuzz
```

### Common mistakes

```nl
intAge = 30;
ifIntAgeOver(17) { printLine "adult"; }
```

```text
error: line 2: put the test in brackets: if(intAgeOver(...))
```

```nl
intAge = 30;
if(intAgeOver(17)) printLine "adult";
```

```text
error: line 2: follow the test with a { } block
```

## 10. if: pick a value

With a comma, an `if` picks a value. It goes wherever a value goes.

```nl
intAge = 30;
stringGroup = if(intAgeOver(17), "adult")Else("child");
printLine stringGroup;
printLine if(intAgeOver(17), "adult")Else("child");
```

```text
adult
adult
```

`ElseIf` adds more choices. After a `)` the words start with a capital, and after a `}`
they don't.

```nl
listIntAges(5, 18, 40);
listIntAgesEach(printLine if(thisOver(21), "old timer")ElseIf(thisOver(17), "adult")Else("child"));
```

```text
child
adult
old timer
```

In a calculation, in text, in a function and in a lambda:

```nl
function ticket(intAge, intOut) { return if(intAgeOver(17), 12)Else(5); }
intAge = 10;
printLine if(intAgeOver(17), 12)Else(5) * 2;
stringLine("You are ", +if(intAgeOver(17), "an adult")Else("a child"));
printLine stringLine;
printLine intAgeTicket();
listIntAges(5, 18, 40);
listIntAgesEach(intA => if(intAOver(17), intA)Else(0), listIntAdults);
printLine listIntAdults;
```

```text
10
You are a child
5
[0, 18, 40]
```

A checked value can be used in its own choice.

```nl
int?Age = 30;
printLine if(int?AgeHasValue(), int?Age)Else(-1);
```

```text
30
```

There is always an `Else`, so there is always a value.

```nl
intAge = 30;
printLine if(intAgeOver(17), "adult");
```

```text
error: line 2: end with Else(...), so there is always a value
```

Every value has the same type. An int next to a double becomes a double.

```nl
intAge = 30;
printLine if(intAgeOver(17), "adult")Else(0);
```

```text
error: line 2: every value in an if must have the same type, not string and int
```

One value `if` can't hold another.

```nl
intAge = 30;
printLine if(intAgeOver(17), if(intAgeOver(64), "senior")Else("adult"))Else("child");
```

```text
error: line 2: one value if cannot hold another; use ElseIf, or give the inner one a name
```

With a comma it can't do something, only give a value.

```nl
intAge = 30;
if(intAgeOver(17), printLine "adult");
```

```text
error: line 2: to do something, write if(...) { ... }; an if with a comma picks a value, so it goes after = or print
```

## 11. Loops

### Counting

`loop` includes both ends. `this` is the current number.

```nl
loop(1, 5) { print this; print " "; }
printLine;
```

```text
1 2 3 4 5 
```

If the first number is bigger, nothing runs.

```nl
loop(5, 1) { printLine this; }
printLine "done";
```

```text
done
```

### A loop in a loop

`this` is always the innermost loop. Give the outer one a name.

```nl
loop(1, 3, intRow) {
    loop(1, 4) { print intRow * this; print " "; }
    printLine;
}
```

```text
1 2 3 4 
2 4 6 8 
3 6 9 12 
```

A total for each row, and one for everything:

```nl
intAll = 0;
loop(1, 3, intRow) {
    intTotal = 0;
    loop(1, 4) { intTotal(+this); intAll(+(intRow * this)); }
    print intTotal;
    print " ";
}
printLine;
printLine intAll;
```

```text
10 10 10 
60
```

### Every item in a list

Put what to do in the brackets. `this` is the current item, and `printLine` alone prints it.

```nl
listStringNames("Ann", "Bob");
listStringNamesEach(printLine);
listStringNamesEach(printLine this + "!");
listStringNamesEach(print this + " ");
printLine;
listStringNamesEach(printLine thisLength());
```

```text
Ann
Bob
Ann!
Bob!
Ann Bob 
3
3
```

Put a function there and it runs on every item. The last place says where the answers go:
printed, into a new list, or back into the same list with `this`.

```nl
function shout(stringText, stringOut) { stringOut = stringText + "!"; }
listStringNames("Ann", "Bob");
listStringNamesEach(Shout, printLine);
listStringNamesEach(Shout, listStringLoud);
printLine listStringLoud;
listStringNamesEach(Shout, this);
printLine listStringNames;
```

```text
Ann!
Bob!
[Ann!, Bob!]
[Ann!, Bob!]
```

The function can take more inputs, calls can follow each other, and built-in actions work
too.

```nl
function withdraw(intBalance, intAmount, intResult) { intResult = intBalance - intAmount; }
listIntWallets(100, 50);
listIntWalletsEach(Withdraw(5), printLine);
listIntWalletsEach(Withdraw(5)Withdraw(1), printLine);
listStringNames("Ann", "Robert");
listStringNamesEach(Length, listIntSizes);
printLine listIntSizes;
```

```text
95
45
94
44
[3, 6]
```

A model's own functions work on a list of that model, with their small letter.

```nl
model pet { stringName; function label(stringOut) { stringOut = "pet " + self.stringName; } }
petRex("Rex");
petTom("Tom");
listPetAll(petRex, petTom);
listPetAllEach(label, printLine);
```

```text
pet Rex
pet Tom
```

```nl
function shout(stringText, stringOut) { stringOut = stringText + "!"; }
listStringNames("Ann", "Bob");
listStringNamesEach(Shout);
```

```text
error: line 3: say where the answers go, as in Each(Shout, printLine) or Each(Shout, listStringNew)
```

To do more than one thing, use a block.

```nl
listStringNames("Ann", "Bob");
listStringNamesEach() { print this; print ": "; printLine thisLength(); }
```

```text
Ann: 3
Bob: 3
```

With a loop inside the block, name the item, because `this` is then the inner loop's.

```nl
listStringNames("Ann", "Bob");
listStringNamesEach(stringName) {
    loop(1, 2) { print stringName; print this; print " "; }
}
printLine;
```

```text
Ann1 Ann2 Bob1 Bob2 
```

### Until something is true

`untilMax` repeats until the test is true, but never more than the number you give. So a
loop can't run forever.

```nl
intSize = 1;
intSizeOver(100) untilMax(50) { intSize(*3); }
printLine intSize;
intSize = 1;
intSizeOver(100) untilMax(2) { intSize(*3); }
printLine intSize;
```

```text
243
9
```

## 12. Lists

Put `list` before any type.

```nl
listIntPrices(5, 12, 20);
listStringNames("Ann", "Bob");
listDoubleSizes(1.5, 2);
listBoolAnswers(true, false);
listIntEmpty;
printLine listIntPrices;
printLine listStringNames;
printLine listDoubleSizes;
printLine listBoolAnswers;
printLine listIntEmpty;
```

```text
[5, 12, 20]
[Ann, Bob]
[1.5, 2]
[true, false]
[]
```

```nl
listIntPrices(5, 12);
listIntPricesAdd(20);
printLine listIntPrices;
printLine listIntPricesLength();
printLine listIntPricesSum();
printLine listIntPricesMax();
```

```text
[5, 12, 20]
3
37
20
```

```nl
listIntPrices(5);
listIntPricesAdd("six");
printLine listIntPrices;
```

```text
error: line 2: expected an int, got a string
```

```nl
listIntEmpty;
printLine listIntEmptyMax();
```

```text
stops: line 2: Max of an empty list
```

Setting one list to another copies it.

```nl
listIntA(1, 2);
listIntB = listIntA;
if(listIntAEquals(listIntB)) { printLine "same"; }
listIntBAdd(3);
if(listIntAEquals(listIntB)) { printLine "same"; } else { printLine "different"; }
printLine listIntA;
```

```text
same
different
[1, 2]
```

### Making a new list

Say what each item becomes, with `this` as the item. The last place says where the answers go.

```nl
listIntPrices(5, 12, 20);
listIntPricesEach(this * 2, listIntDouble);
printLine listIntDouble;
listIntPricesEach(if(thisOver(10), "dear")Else("cheap"), listStringLabels);
printLine listStringLabels;
listIntPricesEach(this * 2, printLine);
```

```text
[10, 24, 40]
[cheap, dear, dear]
10
24
40
```

You can name the item instead. This is a lambda, a small function without a name.

```nl
listIntPrices(5, 12, 20);
listIntPricesEach(intP => intP * 2, listIntDouble);
printLine listIntDouble;
```

```text
[10, 24, 40]
```

```nl
listIntPrices(5, 12, 20);
listIntPricesEach(intP => intP * 2);
```

```text
error: line 2: say where the answers go, as in Each(intP => ..., printLine) or Each(intP => ..., listIntNew)
```

Inside a lambda, use its own name, not `this`.

```nl
listIntPrices(5, 12, 20);
listIntPricesEach(intP => this * 2, listIntDouble);
```

```text
error: line 2: 'this' is unclear here; use intP, the lambda's own name
```

### One item

`At` gives the item at a place. The first is 0, and `end` is the last:

```nl
listStringNames("Ann", "Bob", "Cy");
printLine listStringNamesAt(0);
printLine listStringNamesAt(end);
listStringNamesAt(1, stringSecond);
printLine stringSecond;
if(listStringNamesAt(0)Equals("Ann")) { printLine "Ann is first"; }
```

```text
Ann
Cy
Bob
Ann is first
```

A place that isn't there stops the program. That goes for -1 too, because it is usually a
calculation that went wrong:

```nl
listIntPrices(5, 12);
printLine listIntPricesAt(2);
```

```text
stops: line 2: there is no item 2 in a list of 2; the first is 0
```

```nl
listIntPrices(5, 12);
intPlace = 0;
printLine listIntPricesAt(intPlace - 1);
```

```text
stops: line 3: there is no item -1 in a list of 2; the first is 0
```

You get a copy, so changing it leaves the list as it was:

```nl
model pet { stringName; intAge = 1; }
petRex("Rex");
listPetAll(petRex);
listPetAllAt(0, petFirst);
petFirst.intAge(+4);
printLine petFirst;
printLine listPetAll;
```

```text
Pet(Name=Rex, Age=5)
[Pet(Name=Rex, Age=1)]
```

### A list from text

`Split` cuts text into a list. Say what to cut at: `newLine` for lines, or any text. Leave it out
to get the letters:

```nl
stringRow = "G1 X5";
stringRowSplit(" ", listStringWords);
printLine listStringWords;
stringRowSplit(, listStringLetters);
printLine listStringLetters;
printLine stringRowSplit("X")At(1);
printLine stringRowSplit()Length();
```

```text
[G1, X5]
[G, 1,  , X, 5]
5
5
```

A file you read is the usual place for `newLine`. Each step can fill a list, and the next goes on
with it:

```nl csharp
target csharp;
using System.IO;
stringFile = File.ReadAllText("examples/prices.txt");
stringFileSplit(newLine, listStringRows)Split(", ", listStringCells)Split(, listStringLetters);
printLine listStringRowsLength();
printLine listStringCellsLength();
printLine listStringLettersLength();
```

```text
3
6
16
```

`Split` on a list cuts every item, and gives one list with all the pieces.

Two separators in a row have an empty text between them. Leave those out with `Where`:

```nl
stringRow = "a,,b";
printLine stringRowSplit(",");
stringRowSplit(",")Where(thisLength()Over(0), listStringFull);
printLine listStringFull;
```

```text
[a, , b]
[a, b]
```

An empty text gives an empty list:

```nl
stringRow = "";
printLine stringRowSplit(newLine);
printLine "a" + "-b" | Split("-");
```

```text
[]
[a, b]
```

```nl
stringRow = "a b";
stringRowSplit(listStringWords);
printLine listStringWords;
```

```text
error: line 2: say what to split on first: Split(newLine, listStringWords) for lines, Split(" ", listStringWords) for words, or Split(, listStringWords) for letters
```

```nl
stringRow = "a b";
printLine stringRowSplit("");
```

```text
error: line 2: to get the letters leave the separator out, as in Split(, listStringLetters)
```

### Changing every item

With `this` in the last place, the answers go back into the same list.

```nl
listIntPrices(5, 12, 20);
listIntPricesEach(this + 1, this);
printLine listIntPrices;
```

```text
[6, 13, 21]
```

Changing `this` inside a block changes a copy, not the list.

```nl
listIntPrices(5, 12);
listIntPricesEach() { this(+1); print this; print " "; }
printLine;
printLine listIntPrices;
```

```text
6 13 
[5, 12]
```

### Doing one thing for each item

A lambda can also do something. Then there is no answer to put anywhere.

```nl
listIntPrices(5, 12);
intTotal = 0;
listIntPricesEach(intP => intTotal(+intP));
printLine intTotal;
listIntCopy;
listIntPricesEach(intP => listIntCopyAdd(intP + 1));
printLine listIntCopy;
```

```text
17
[6, 13]
```

### A list inside every item

An `Each` can stand inside an `Each`. This goes over every team, and over each team's players.

```nl
model team { stringName; listStringPlayers; }
listStringReds("Ann", "Bob"); listStringBlues("Cy");
teamRed("Red", listStringReds); teamBlue("Blue", listStringBlues);
listTeamAll(teamRed, teamBlue);
listTeamAllEach(this.listStringPlayersEach(printLine));
```

```text
Ann
Bob
Cy
```

A field of every item makes a new list. When the field is a list itself, they are joined.

```nl
model team { stringName; listStringPlayers; }
listStringReds("Ann", "Bob"); listStringBlues("Cy");
teamRed("Red", listStringReds); teamBlue("Blue", listStringBlues);
listTeamAll(teamRed, teamBlue);
listTeamAllEach(this.stringName, listStringTeams);
printLine listStringTeams;
listTeamAllEach(this.listStringPlayers, listStringEveryone);
printLine listStringEveryone;
```

```text
[Red, Blue]
[Ann, Bob, Cy]
```

A list has no fields of its own, so say `Each`.

```nl
model team { stringName; listStringPlayers; }
listStringReds("Ann", "Bob"); listStringBlues("Cy");
teamRed("Red", listStringReds); teamBlue("Blue", listStringBlues);
listTeamAll(teamRed, teamBlue);
printLine listTeamAll.stringName;
```

```text
error: line 5: a list has no stringName, but its items may; say so with Each, as in listTeamAllEach(this.stringName, ...)
```

Use a block when you need both.

```nl
model team { stringName; listStringPlayers; }
listStringReds("Ann", "Bob"); listStringBlues("Cy");
teamRed("Red", listStringReds); teamBlue("Blue", listStringBlues);
listTeamAll(teamRed, teamBlue);
listTeamAllEach(teamOne) { teamOne.listStringPlayersEach(stringOne) { printLine teamOne.stringName + ": " + stringOne; } }
```

```text
Red: Ann
Red: Bob
Blue: Cy
```

The inner answers would be replaced by the next team, so this is rejected.

```nl
model team { stringName; listStringPlayers; }
listStringReds("Ann", "Bob"); listStringBlues("Cy");
teamRed("Red", listStringReds); teamBlue("Blue", listStringBlues);
listTeamAll(teamRed, teamBlue);
listTeamAllEach(this.listStringPlayersEach(this + "!", listStringLoud));
printLine listStringLoud;
```

```text
error: line 5: each pass would replace the answers of the one before; join the lists first, as in Each(this.listStringPlayers, listStringAll)
```

### Only some items

`Where` keeps the items that pass a test.

```nl
function isEven(intN, boolOut) { boolOut = this(%2)Equals(0); }
listIntPrices(5, 12, 20, 7);
listIntPricesWhere(Over(10), listIntHigh);                // into a new list
printLine listIntHigh;
printLine listIntPricesWhere(Within(6, 12));              // any test
printLine listIntPricesWhere(IsEven);                     // your own function
printLine listIntPricesWhere(thisUnder(6) or thisOver(15));   // more tests
printLine listIntPricesWhere(this(%2)Equals(1));          // a calculation
printLine listIntPricesWhere(intP => intPOver(10));       // with a name
printLine listIntPricesWhere(Over(10))Length();           // then something else
listIntPricesWhere(Over(10), this);                       // back into the same list
printLine listIntPrices;
```

```text
[12, 20]
[12, 7]
[12, 20]
[5, 20]
[5, 7]
[12, 20]
2
[12, 20]
```

Follow it with `Each` to change what is left.

```nl
listIntPrices(5, 12, 20);
listIntPricesWhere(Over(10))Each(this * 2, listIntDouble);
printLine listIntDouble;
listIntPricesWhere(Over(10))Each(printLine);
```

```text
[24, 40]
12
20
```

For models, test a field with `this.`, or name the model's own function.

```nl
model pet { stringName; intAge; function isOld(boolOut) { boolOut = self.intAgeOver(8); } }
petRex("Rex", 9); petTom("Tom", 3);
listPetAll(petRex, petTom);
printLine listPetAllWhere(this.intAgeUnder(5));
printLine listPetAllWhere(isOld);
listPetAllWhere(isOld)Each(this.stringName, printLine);
```

```text
[Pet(Name=Tom, Age=3)]
[Pet(Name=Rex, Age=9)]
Rex
```

```nl
listIntPrices(5, 12, 20);
printLine listIntPricesWhere(Over(10) and Under(15));
```

```text
error: line 2: to join tests, start each with this, as in Where(thisOver(...) and this...)
```

```nl
listIntPrices(5, 12, 20);
listIntPricesWhere(Over(10));
```

```text
error: line 2: end Where(...) with where the answer goes, such as listIntNew, or print it
```

### Any and Every

`Any` asks whether at least one item passes. `Every` asks whether all of them do. They take the
same tests as `Where`.

```nl
listIntPrices(5, 12, 20);
if(listIntPricesAny(Over(15))) { printLine "one is dear"; }
if(listIntPricesEvery(Over(15))) { printLine "all are dear"; } else { printLine "not all"; }
printLine listIntPricesEvery(Over(1));
listIntPricesAny(Equals(12), boolFound);
printLine boolFound;
```

```text
one is dear
not all
true
true
```

In an empty list nothing passes, and nothing fails either.

```nl
listIntNone();
printLine listIntNoneAny(Over(1));
printLine listIntNoneEvery(Over(1));
```

```text
false
true
```

```nl
model team { stringName; listStringPlayers; }
listStringReds("Ann", "Bob"); listStringBlues("Cy");
teamRed("Red", listStringReds); teamBlue("Blue", listStringBlues);
listTeamAll(teamRed, teamBlue);
if(listTeamAllAny(this.listStringPlayersAny(Equals("Cy")))) { printLine "Cy plays"; }
```

```text
Cy plays
```

```nl
listIntPrices(5, 12);
if(listIntPricesWhere(Over(10))) { printLine "yes"; }
```

```text
error: line 2: test a list with Any, Every or Length
```

### Part of a list, or backwards

Start with the first position, the last one and the step. Counting starts at 0, and `end`
is the last item. It works with every kind of `Each`.

```nl
listIntPrices(5, 12, 20, 31);
listIntPricesEach(1, 2, 1, printLine);
listIntPricesEach(end, 0, -1) { print this; print " "; }
printLine;
listIntPricesEach(end, 0, -1, intPrice) { print intPrice; print " "; }
printLine;
listIntPricesEach(0, end, 2, intP => intP * 10, listIntEveryOther);
printLine listIntEveryOther;
listIntPricesEach(0, 1, 1, intP => 0, this);
printLine listIntPrices;
```

```text
12
20
31 20 12 5 
31 20 12 5 
[50, 200]
[0, 0, 20, 31]
```

```nl
listIntPrices(5, 12);
listIntPricesEach(0, 5, 1, printLine);
```

```text
stops: line 2: range goes outside listIntPrices
```

```nl
listIntPrices(5, 12);
listIntPricesEach(0, 1) { printLine this; }
```

```text
error: line 2: a range is first, last and step, as in Each(end, 0, -1)
```

### One word for every loop over a list

Earlier versions also had `For` and `ForUpdate`.

```nl
listIntPrices(5, 12);
listIntPricesForUpdate(intP => intP + 1);
```

```text
error: line 2: write listIntPricesEach(...) instead of ForUpdate
```

## 13. Maps

A map finds a value by a text. Other languages call it a dictionary, `dict`, `Map`, `HashMap` or
lookup table. The name says what the values are, so `mapDoublePrices` holds doubles:

```nl
mapDoublePrices("tea", 5, "milk", 2.5);
printLine mapDoublePrices;
printLine mapDoublePricesAt("tea");
```

```text
{tea: 5, milk: 2.5}
5
```

| Write | What it does |
| --- | --- |
| `mapIntAges("Ann", 30, "Bob", 41);` | puts values in, each after its key |
| `mapIntAges();` | makes it empty |
| `mapIntAgesAt("Ann")` | the value; [fails](#17-when-something-fails) when it isn't there |
| `mapIntAgesAt("Ann")Or(0)` | the value, or 0 when it isn't there |
| `mapIntAgesHas("Ann")` | is it there? |
| `mapIntAgesRemove("Ann");` | takes it out |
| `mapIntAgesLength()` | how many |
| `mapIntAgesKeys()`, `mapIntAgesValues()` | a list of the keys, or of the values |
| `mapIntAgesEach(stringName, intAge) { }` | does something with each key and its value |

### Putting values in

A new key goes at the end. A key that is already there gets the new value and keeps its place:

```nl
mapIntAges("Ann", 30);
mapIntAges("Bob", 41);
mapIntAges("Ann", 31);
printLine mapIntAges;
mapIntAges();
printLine mapIntAges;
printLine mapIntAgesLength();
```

```text
{Ann: 31, Bob: 41}
{}
0
```

The key may be any text. Capitals and spaces count:

```nl
stringName = "Ann";
intAge = 30;
mapIntAges(stringName, intAge, stringName + " Lee", intAge + 1, "ann", 7);
printLine mapIntAges;
```

```text
{Ann: 30, Ann Lee: 31, ann: 7}
```

Each key needs a value, and the value must be what the name says:

```nl
mapIntAges("Ann", 30, "Bob");
printLine mapIntAges;
```

```text
error: line 1: a map takes a text and its value, as in mapIntAges("Ann", ...)
```

```nl
mapIntAges("Ann", "thirty");
printLine mapIntAges;
```

```text
error: line 1: expected an int, got a string
```

```nl
mapIntAges(1, 30);
printLine mapIntAges;
```

```text
error: line 1: expected a string, got a int
```

```nl
mapIntAges("Ann", 30);
mapIntAgesAdd("Bob", 41);
```

```text
error: line 2: write mapIntAges(key, value); Add is for lists
```

### Getting a value

```nl
mapIntAges("Ann", 30);
printLine mapIntAgesAt("Ann") + 1;
mapIntAgesAt("Ann", intAnn);
printLine intAnn;
if(mapIntAgesAt("Ann")Over(18)) { printLine "adult"; }
printLine mapIntAgesAt("Bob")Or(0);
```

```text
31
30
adult
0
```

Without `Or`, a key that isn't there stops the program:

```nl
mapIntAges("Ann", 30);
printLine mapIntAgesAt("Bob");
```

```text
stops: line 2: there is no "Bob" in the map
```

`Failed` handles it, as for any other call that can fail:

```nl
mapIntAges("Ann", 30);
intBob = 1;
mapIntAgesAt("Bob", intBob)Failed(stringWhy) { printLine stringWhy; }
printLine intBob;
```

```text
there is no "Bob" in the map
1
```

Leaving out `At` is an error:

```nl
mapIntAges("Ann", 30);
printLine mapIntAges("Ann");
```

```text
error: line 2: to take one value out write mapIntAgesAt(...)
```

### Is it there?

```nl
mapIntAges("Ann", 30);
if(mapIntAgesHas("Ann")) { printLine "Ann is here"; }
printLine mapIntAgesHas("Bob");
mapIntAgesHas("Bob", boolBob);
if(boolBobEquals(false)) { printLine "no Bob"; }
```

```text
Ann is here
false
no Bob
```

### Taking one out

Nothing happens when it isn't there:

```nl
mapIntAges("Ann", 30, "Bob", 41);
mapIntAgesRemove("Ann");
mapIntAgesRemove("Cy");
printLine mapIntAges;
```

```text
{Bob: 41}
```

### Every key and value

They come in the order they were put in:

```nl
mapIntAges("Ann", 30, "Bob", 41);
mapIntAgesEach(stringName, intAge) { print stringName + " is "; printLine intAge; }
```

```text
Ann is 30
Bob is 41
```

The names hold copies. To change the map, put the new value in. The loop goes over the map as it
was at the start:

```nl
mapIntAges("Ann", 30, "Bob", 41);
mapIntAgesEach(stringName, intAge) {
    mapIntAges(stringName, intAge + 1);
    if(intAgeOver(40)) { mapIntAgesRemove("Ann"); }
}
printLine mapIntAges;
```

```text
{Bob: 42}
```

For only the keys or only the values, take the list. Everything a [list](#12-lists) does works on it:

```nl
mapIntAges("Bob", 41, "Ann", 30);
mapIntAgesKeys()Each(printLine);
mapIntAgesValues(listIntAges);
printLine listIntAgesSum();
printLine mapIntAgesValues()Max();
mapIntAgesKeys()Where(Equals("Ann"), listStringFound);
printLine listStringFound;
```

```text
Bob
Ann
71
41
[Ann]
```

```nl
mapIntAges("Ann", 30);
mapIntAgesEach(printLine);
```

```text
error: line 2: Each on a map takes two names and a block, as in Each(stringKey, intValue) { ... }; for one of them use Keys() or Values()
```

### Counting

`At` with `Or(0)` starts a new key at 0:

```nl
stringText = "to be or not to be";
mapIntWords();
stringTextSplit(" ")Each(stringWord) { mapIntWords(stringWord, mapIntWordsAt(stringWord)Or(0) + 1); }
printLine mapIntWords;
```

```text
{to: 2, be: 2, or: 1, not: 1}
```

A map that is filled in a loop must be made before it, or every turn would start a new one:

```nl
listStringNames("Ann", "Bob");
listStringNamesEach(stringName) { mapIntSizes(stringName, stringNameLength()); }
printLine mapIntSizes;
```

```text
error: line 3: mapIntSizes does not exist here
```

### Maps of anything

The values may be any type of your own. A map copies what goes in and what comes out, like a list:

```nl
enum size { Small, Large }
model pet { stringName; intAge = 1; }
mapStringHomes("Ann", "Rome");
mapBoolOpen("Monday", true, "Sunday", false);
mapSizeShirts("Ann", size.Large);
printLine mapStringHomes;
if(mapBoolOpenAt("Monday")) { printLine "open"; }
printLine mapSizeShirtsAt("Ann");
petRex("Rex");
mapPetAll("first", petRex);
mapPetAllAt("first", petCopy);
petCopy.intAge(+4);
printLine petCopy;
printLine mapPetAll;
mapPetOther = mapPetAll;
mapPetOther("second", petRex);
printLine mapPetOtherLength();
printLine mapPetAllLength();
```

```text
{Ann: Rome}
open
Large
Pet(Name=Rex, Age=5)
{first: Pet(Name=Rex, Age=1)}
2
1
```

### Maps in functions, models and JSON

A map can go into a function and be its answer:

```nl
function lengths(listStringWords, mapIntOut) {
    listStringWordsEach(stringWord) { mapIntOut(stringWord, stringWordLength()); }
}
function price(mapIntPrices, stringWhat, intOut) { mapIntPricesAt(stringWhat, intOut); }
listStringWords("one", "three");
listStringWordsLengths(mapIntSizes);
printLine mapIntSizes;
printLine mapIntSizesPrice("one");
printLine mapIntSizesPrice("two")Or(0);
```

```text
{one: 3, three: 5}
3
0
```

In a model it starts empty:

```nl
model shop { stringName; mapIntStock; }
shopCorner("Corner");
shopCorner.mapIntStock("tea", 4, "milk", 2);
printLine shopCorner;
printLine shopCorner.mapIntStockAt("tea");
```

```text
Shop(Name=Corner, Stock={tea: 4, milk: 2})
4
```

`FromJson` fills it. Every value must fit:

```nl
stringBody = '{"tea": 4, "milk": 2}';
stringBodyFromJson(mapIntStock);
printLine mapIntStock;
stringBad = '{"tea": "four"}';
stringBadFromJson(mapIntStock)Failed(stringWhy) { printLine stringWhy; }
```

```text
{tea: 4, milk: 2}
"tea" must be a whole number
```

### What a map does not do

```nl
mapIntA("x", 1);
mapIntB("x", 1);
if(mapIntAEquals(mapIntB)) { printLine "same"; }
```

```text
error: line 3: compare the values of a map one by one
```

```nl
dictIntAges("Ann", 30);
printLine dictIntAges;
```

```text
error: line 1: call it mapIntAges; map is the word for a dict here
```

## 14. Functions

The first place is the value you call it on. The last place is the answer.

```nl
function withdraw(intBalance, intAmount, intResult) {
    intResult = intBalance - intAmount;
}
intWallet = 100;
intWalletWithdraw(30, intLeft);
printLine intLeft;
printLine intWallet;
```

```text
70
100
```

`return` gives the answer and leaves the function.

```nl
function group(intAge, stringOut) {
    if(intAgeOver(17)) { return "adult"; }
    return "child";
}
intAge = 10;
printLine intAgeGroup();
```

```text
child
```

With only one place, the answer is an int. `this` is the number it was called on.

```nl
function twice(intN) { return this * 2; }
intAge = 10;
printLine intAgeTwice();
```

```text
20
```

A function can work on any type.

```nl
function shout(stringText, stringOut) { stringOut = stringText + "!"; }
function half(doubleN, doubleOut) { doubleOut = doubleN / 2; }
function average(listDoubleItems, doubleOut) {
    doubleOut = listDoubleItemsSum() / listDoubleItemsLength();
}
stringName = "Ann";
printLine stringNameShout();
doubleSize = 5;
printLine doubleSizeHalf();
listDoubleSizes(1, 2, 6);
printLine listDoubleSizesAverage();
```

```text
Ann!
2.5
3
```

A function works on copies, so it never changes your variables.

```nl
function addOne(listIntItems, intOut) { listIntItemsAdd(1); listIntItemsLength(intOut); }
listIntPrices(5, 12);
printLine listIntPricesAddOne();
printLine listIntPrices;
```

```text
3
[5, 12]
```

### A function that gives nothing back

Most functions give an answer, because the answer is what goes on to the next call in a line. Some have
none: they only check something, or only [change a database](#a-database). Write `null` where the answer would be:

```nl
function check(intHours, null) {
    if(intHoursOver(8)) { fail "that is too long"; }
}
intHours = 9;
intHoursCheck()Failed(stringWhy) { printLine stringWhy; }
intHours = 7;
intHoursCheck();
printLine "fine";
```

```text
that is too long
fine
```

A requirement can be the whole check, and then the block stays empty:

```nl
function positive(intOne : > 0 ? fail "it must be more than 0", null) { }
example positive(-1) fails;
intLeft = 0;
intLeftPositive()Failed(stringWhy) { printLine stringWhy; }
```

```text
it must be more than 0
```

It works in a model too, and for every item of a list:

```nl
model tool {
    stringName;
    function check(null) { if(self.stringNameEquals("")) { fail "a tool needs a name"; } }
}
function ready(listToolAll, null) { listToolAllEach(check); }
toolA("Drill");
toolB("");
listToolAll(toolA, toolB);
listToolAllReady()Failed(stringWhy) { printLine stringWhy; }
```

```text
a tool needs a name
```

There is nothing to pass on, so it can be the last call in a line, and nothing can follow it:

```nl
function twice(intN, intOut) { intOut = intN * 2; }
function check(intHours, null) { if(intHoursOver(8)) { fail "that is too long"; } }
intHours = 5;
intHoursTwice()Check()Failed(stringWhy) { printLine stringWhy; }
```

```text
that is too long
```

```nl
function twice(intN, intOut) { intOut = intN * 2; }
function check(intHours, null) { if(intHoursOver(8)) { fail "that is too long"; } }
intHours = 5;
intHoursCheck()Twice(intOut);
```

```text
error: line 4: Check gives nothing back, so it has no value to use; put it last, on its own line
```

It has no value to print or keep:

```nl
function check(intHours, null) { if(intHoursOver(8)) { fail "that is too long"; } }
intHours = 5;
printLine intHoursCheck();
```

```text
error: line 3: Check gives nothing back, so it has no value to use; put it last, on its own line
```

```nl
function check(intHours, null) { return intHours; }
```

```text
error: line 1: this function gives nothing back; put the answer's name last instead of null
```

A function works on copies, so without an answer it must be able to fail or run SQL. Otherwise it does nothing:

```nl
function twice(intN, null) { intN(*2); }
```

```text
error: line 1: this function does nothing: it gives nothing back, runs no SQL and cannot fail
```

```nl
model person {
    intAge;
    function birthday(null) { self.intAge(+1); }
}
```

```text
error: line 3: self is a copy, so this change would be lost; give the changed one back instead of null
```

`null` goes last, and there must be something to work on:

```nl
function check(null, intHours) { fail "no"; }
```

```text
error: line 1: null goes last, where the answer would be
```

```nl
function check(null) { fail "no"; }
```

```text
error: line 1: check needs something to work on, as in check(intAmount, null)
```

If the last name is never set, you are told about `null`:

```nl
function check(intHours, intMost) { if(intHoursOver(8)) { fail "that is too long"; } }
```

```text
error: line 1: not every path sets intMost; start the function with intMost = ...; or put null last if it gives nothing back
```

### An input that may be missing

A `?` means the same here as [everywhere else](#7-values-that-may-be-empty): there is a value, or there is nothing.
The call can give it, leave it out, or say `null`:

```nl
function compare(intNew, int?Old, intChange) {
    if(int?OldHasValue()) { intChange = intNew - int?Old; }
    else { intChange = intNew; }
}
intPrice = 100;
intPriceCompare(80, intChange);      // a value
printLine intChange;
intPriceCompare(intChange);          // left out: the last name is where the answer goes
printLine intChange;
printLine intPriceCompare(null);     // nothing, on purpose
int?Last;
printLine intPriceCompare(int?Last); // a name that is empty
```

```text
20
100
100
100
```

Nothing is not the same as 0. With 0 the function compares with 0:

```nl
function compare(intNew, int?Old, intChange) {
    if(int?OldHasValue()) { intChange = intNew - int?Old; }
    else { intChange = -1; }
}
intPrice = 100;
printLine intPriceCompare(0);
printLine intPriceCompare();
```

```text
100
-1
```

You can only leave out the last ones. To skip one before that, write `null`:

```nl
function describe(stringName, int?Age, string?Town, stringOut) {
    stringOut(stringName, +", ", +int?AgeOr(0), +", ", +string?TownOr("no town"));
}
stringPerson = "Ann";
printLine stringPersonDescribe();
printLine stringPersonDescribe(30);
printLine stringPersonDescribe(null, "Leeds");
```

```text
Ann, 0, no town
Ann, 30, no town
Ann, 0, Leeds
```

So one before an input that is always needed can't be left out, but it can be `null`:

```nl
function label(stringName, string?Note, intCount, stringOut) {
    stringOut(+stringName, +" x", +intCount, +string?NoteOr(""));
}
stringTool = "Drill";
printLine stringToolLabel(null, 3);
printLine stringToolLabel(" (worn)", 3);
```

```text
Drill x3
Drill x3 (worn)
```

An input without a `?` never takes `null`:

```nl
function plus(intA, intB, intOut) { intOut = intA + intB; }
intPrice = 100;
printLine intPricePlus(null);
```

```text
error: line 3: Plus always needs intB, so it cannot be null
```

And inside, you must check it first:

```nl
function compare(intNew, int?Old, intChange) { intChange = intNew - int?Old; }
intPrice = 100;
printLine intPriceCompare(80);
```

```text
error: line 1: int?Old may be null; check HasValue or use Or
```

The first input can have a `?` too. Then the call works on a name that may be empty:

```nl
function show(string?Name, stringOut) { return string?NameOr("nobody"); }
string?Winner;
printLine string?WinnerShow();
string?Winner = "Ann";
printLine string?WinnerShow();
```

```text
nobody
Ann
```

[Requirements](#16-requirements-and-defaults) work with it as well.

### An answer that may be missing

Put the `?` in the name of the answer. It starts empty, so only set it when there is one:

```nl
function half(intN, int?Out) { if(intN(%2)Equals(0)) { int?Out = intN / 2 | Floor; } }
intEight = 8;
intNine = 9;
intEightHalf(int?Answer);
if(int?AnswerHasValue()) { printLine int?Answer; }
intNineHalf(int?Answer);
if(int?AnswerHasValue()) { printLine int?Answer; } else { printLine "no half"; }
```

```text
4
no half
```

The one who calls can't forget it. The answer goes into a name with a `?`:

```nl
function half(intN, int?Out) { if(intN(%2)Equals(0)) { int?Out = intN / 2 | Floor; } }
intEight = 8;
intNine = 9;
intEightHalf(intAnswer);
printLine intAnswer;
```

```text
error: line 4: this may give nothing, so name it int?Answer, or say what to use instead with Or(...)
```

Or say what to use instead:

```nl
function half(intN, int?Out) { if(intN(%2)Equals(0)) { int?Out = intN / 2 | Floor; } }
intEight = 8;
intNine = 9;
printLine intEightHalf()Or(0);
printLine intNineHalf()Or(0);
if(intNineHalf()HasValue()) { printLine "even"; } else { printLine "odd"; }
```

```text
4
0
odd
```

```nl
function half(intN, int?Out) { if(intN(%2)Equals(0)) { int?Out = intN / 2 | Floor; } }
intEight = 8;
intNine = 9;
printLine intNineHalf() + 1;
```

```text
error: line 4: Half may give nothing; put the answer in a name with ?, such as int?Found, or say what to use instead with Or(...)
```

It works for a model of yours too, and `null` can be the answer:

```nl
model tool { intId; stringName; }
function find(listToolAll, intId, tool?Found) {
    listToolAllEach(toolOne) { if(toolOne.intIdEquals(intId)) { tool?Found = toolOne; } }
}
toolDrill(1, "Drill");
toolMill(2, "End mill");
listToolAll(toolDrill, toolMill);
listToolAllFind(2, tool?Mine);
if(tool?MineHasValue()) { printLine tool?Mine.stringName; }
listToolAllFind(9, tool?Mine);
if(tool?MineHasValue()) { printLine tool?Mine.stringName; } else { printLine "no such tool"; }
```

```text
End mill
no such tool
```

```nl
function price(stringSize, int?Price) {
    if(stringSizeEquals("small")) { return 5; }
    if(stringSizeEquals("large")) { return 9; }
    return null;
}
stringSize = "huge";
printLine stringSizePrice()Or(-1);
```

```text
-1
```

Nothing is not a failure. Use `fail` when something is wrong, and `?` when nothing is a normal answer. A function can have
both. `Failed` is only for the failure, and `Or` gives its value in both cases:

```nl
function half(intN, int?Out) {
    if(intNUnder(0)) { fail "below 0"; }
    if(intN(%2)Equals(0)) { int?Out = intN / 2 | Floor; }
}
intBad = -4;
intBadHalf(int?Out)Failed(stringWhy) { int?Out = null; printLine stringWhy; }
printLine int?OutOr(0);
printLine intBadHalf()Or(0);
```

```text
below 0
0
0
```

A list has no `?`. Give an empty list:

```nl
function evens(intMost, listInt?Out) { listInt?Out(); }
```

```text
error: line 1: lists cannot be nullable
```

### What a function may not do

```nl
function show(intN, intOut) { printLine intN; intOut = intN; }
```

```text
error: line 1: a function cannot print
```

```nl
globalIntRate = 5;
function rate(intN, intOut) { intOut = intN * globalIntRate; }
```

```text
error: line 2: 'globalIntRate' is not allowed in a function
```

```nl
function count(intN, intOut) { intNCount(intOut); }
```

```text
error: line 1: a function cannot call itself
```

```nl
function group(intAge, stringOut) { if(intAgeOver(17)) { stringOut = "adult"; } }
```

```text
error: line 1: not every path sets stringOut; start the function with stringOut = ...;
```

A function that uses another comes after it.

```nl
function four(intN, intOut) { intOut = intNTwo() * 2; }
function two(intN, intOut) { intOut = intN * 2; }
```

```text
error: line 1: define Two before using it here
```

## 15. Where an answer goes

On its own line, the last place says where the answer goes. Inside another line,
everything in the brackets goes in.

```nl
function withdraw(intBalance, intAmount, intResult) { intResult = intBalance - intAmount; }
intWallet = 100;
intWalletWithdraw(30, intLeft);                     // into a variable
printLine intLeft;
printLine intWalletWithdraw(30);                    // printed
printLine intWalletWithdraw(30) * 2;                // in a calculation
intWalletWithdraw(30, intX => printLine intX);      // to a lambda, then forgotten
if(intWalletWithdraw(30)Over(50)) { printLine "enough left"; }
intWalletWithdraw(30, this);                        // back into intWallet
printLine intWallet;
```

```text
70
70
140
70
enough left
70
```

Calls follow each other. Each works on the answer before it.

```nl
function withdraw(intBalance, intAmount, intResult) { intResult = intBalance - intAmount; }
intWallet = 100;
printLine intWalletWithdraw(30)Withdraw(20);
intWalletWithdraw(30)Withdraw(20, intLeft);
printLine intLeft;
intWalletWithdraw(30)Withdraw(20, this);
printLine intWallet;
```

```text
50
50
50
```

Every step can name its own answer. The next step goes on with it:

```nl
function withdraw(intBalance, intAmount, intResult) { intResult = intBalance - intAmount; }
intWallet = 100;
intWalletWithdraw(30, intMonday)Withdraw(20, intTuesday)Withdraw(5, intFriday);
printLine intMonday;
printLine intTuesday;
printLine intFriday;
```

```text
70
50
45
```

The last step can be anything that works on that answer:

```nl
function shout(stringText, stringOut) { stringOut = stringText + "!"; }
stringRow = "to be or not to be";
stringRowSplit(" ", listStringOne)Each(printLine);
stringRowSplit(" ", listStringTwo)Each(Shout, listStringLoud);
stringRowSplit(" ", listStringThree)Where(Equals("be"), listStringBe)Length(intBe);
stringRowSplit(" ", listStringFour)Add("?");
printLine listStringOneLength();
printLine listStringTwoAt(0) + " " + listStringLoudAt(0);
printLine listStringThreeAt(end) + listStringBeAt(0);
printLine intBe;
printLine listStringFourAt(end);
```

```text
to
be
or
not
to
be
6
to to!
bebe
2
?
```

If a step fails, the steps before it keep their answers:

```nl
function withdraw(intBalance, intAmount, intResult) {
    if(intAmountOver(intBalance)) { fail "not enough"; }
    intResult = intBalance - intAmount;
}
intWallet = 100;
intMonday = 0;
intTuesday = 0;
intWalletWithdraw(30, intMonday)Withdraw(500, intTuesday)Failed(stringWhy) { printLine stringWhy; }
printLine intMonday;
printLine intTuesday;
```

```text
not enough
70
0
```

Inside another line there is no place for names, because the answer is used right there:

```nl
stringRow = "a b";
printLine stringRowSplit(" ", listStringWords)Length();
```

```text
error: line 2: Split takes 1 value here, because its answer is used directly
```

A value that could be an input or the answer is not guessed:

```nl
function shout(stringText, stringMark ?? "!", stringOut) { stringOut = stringText + stringMark; }
stringName = "Ann";
stringNameShout(stringLoud)Shout("?", stringAsk);
printLine stringAsk;
```

```text
error: line 3: stringLoud could be stringMark or the answer; give Shout all its values here
```

An answer can be an input too.

```nl
function withdraw(intBalance, intAmount, intResult) { intResult = intBalance - intAmount; }
intWallet = 100;
intBill = 50;
printLine intWalletWithdraw(intBillWithdraw(10));
```

```text
60
```

The answer has to go somewhere, and there is one way to name it.

```nl
function withdraw(intBalance, intAmount, intResult) { intResult = intBalance - intAmount; }
intWallet = 100;
intWalletWithdraw(30);
```

```text
error: line 3: Withdraw works on int and takes 2 values including the result; end with where the answer goes, or print it
```

```nl
function withdraw(intBalance, intAmount, intResult) { intResult = intBalance - intAmount; }
intWallet = 100;
intLeft = intWalletWithdraw(30);
printLine intLeft;
```

```text
error: line 3: put the name last instead of using =, as in Withdraw(..., intLeft);
```

`this` can't mean two things in one line. Name the loop's number.

```nl
function withdraw(intBalance, intAmount, intResult) { intResult = intBalance - intAmount; }
intWallet = 100;
loop(1, 3) { intWalletWithdraw(this, this); }
```

```text
error: line 3: 'this' would mean two things here; give the item a name, as in loop(1, 3, intRow)
```

```nl
function withdraw(intBalance, intAmount, intResult) { intResult = intBalance - intAmount; }
intWallet = 100;
loop(1, 3, intDay) { intWalletWithdraw(intDay, this); }
printLine intWallet;
```

```text
94
```

## 16. Requirements and defaults

After a colon, say what an input must be. A call that breaks it stops the program, unless you
[handle it](#17-when-something-fails).

```nl
function withdraw(intBalance : > 0, intAmount : > 0 <= intBalance, intResult : >= 0) {
    intResult = intBalance - intAmount;
}
intWallet = 100;
printLine intWalletWithdraw(30);
printLine intWalletWithdraw(500);
```

```text
70
stops: line 1: contract failed: intAmount <= intBalance
```

You can use `>`, `>=`, `<`, `<=`, `==` and `!=`, with a number or an earlier input. The
answer can have a requirement too.

```nl
function take(intStock, intCount, intLeft : >= 0) { intLeft = intStock - intCount; }
intShelf = 5;
printLine intShelfTake(9);
```

```text
stops: line 1: contract failed: intLeft >= 0
```

| After the requirement | Bad value | Missing value |
| --- | --- | --- |
| nothing | stops | stops |
| `? fail "why"` | stops and [says why](#17-when-something-fails) | stops |
| `? 1` | becomes 1 | stops |
| `?? 2` | stops | becomes 2 |
| `? 1 ?? 2` | becomes 1 | becomes 2 |
| `??? 1` | becomes 1 | becomes 1 |

```nl
function cost(intPrice : >= 0, intCount : > 0 <= 100 ? 1 ?? 2, intOut) { intOut = intPrice * intCount; }
intPrice = 10;
printLine intPriceCost(5);
printLine intPriceCost(-3);
printLine intPriceCost();
```

```text
50
10
20
```

```nl
function cost(intPrice, intCount : > 0 ??? 1, intOut) { intOut = intPrice * intCount; }
intPrice = 10;
printLine intPriceCost(-3);
printLine intPriceCost();
```

```text
10
10
```

A default without a requirement, and an empty value passed in:

```nl
function greet(stringName ?? "Guest", stringOut) { stringOut = "Hello " + stringName; }
string?Name;
printLine string?NameGreet();
string?Name = "Ann";
printLine string?NameGreet();
```

```text
Hello Guest
Hello Ann
```

### A requirement for what may be missing

With a `?` in the name, missing is fine and stays missing. The requirement is only for a value:

```nl
function show(intAll, int?Most : > 0, stringOut) {
    stringOut = "all";
    if(int?MostHasValue()) { stringOut("at most ", +int?Most); }
}
intAll = 9;
printLine intAllShow();
printLine intAllShow(null);
printLine intAllShow(3);
printLine intAllShow(0);
```

```text
all
all
at most 3
stops: line 1: contract failed: int?Most > 0
```

| Write | Value 3 | Value 0 | Missing |
| --- | --- | --- | --- |
| `int?Most : > 0` | 3 | stops | nothing |
| `int?Most : > 0 ? 1` | 3 | 1 | nothing |
| `intMost : > 0 ?? 5` | 3 | stops | 5 |

```nl
function show(intAll, int?Most : > 0 ? 1, stringOut) {
    stringOut = "all";
    if(int?MostHasValue()) { stringOut("at most ", +int?Most); }
}
intAll = 9;
printLine intAllShow();
printLine intAllShow(0);
```

```text
all
at most 1
```

Missing can't be nothing and 5 at the same time:

```nl
function show(intAll, int?Most ?? 5, intOut) { intOut = int?MostOr(5); }
```

```text
error: line 1: int?Most stays empty when it is missing; leave out the ? in its name, or the default
```

An answer with a `?` can have a requirement too. It only counts when there is an answer:

```nl
function left(intStock, intTake, int?Left : >= 0) { if(intStockOver(0)) { int?Left = intStock - intTake; } }
intEmpty = 0;
printLine intEmptyLeft(5)Or(-1);
intFull = 3;
printLine intFullLeft(5)Or(-1);
intFullLeft(5, int?Rest);
printLine int?RestOr(-1);
```

```text
-1
-1
stops: line 1: contract failed: int?Left >= 0
```

## 17. When something fails

`fail` stops a function and says why. If nothing handles it, the program stops too.

```nl
function withdraw(intBalance, intAmount : > 0, intLeft) {
    if(intAmountOver(intBalance)) { fail "Not enough money"; }
    intLeft = intBalance - intAmount;
}
intWallet = 100;
printLine intWalletWithdraw(30);
printLine intWalletWithdraw(500);
```

```text
70
stops: line 2: Not enough money
```

A requirement can say why in the same place. After `:` you write what must be true, and after
`? fail` what to say when it isn't.

```nl
function withdraw(intBalance, intAmount : <= intBalance ? fail "Not enough money", intLeft) {
    intLeft = intBalance - intAmount;
}
intWallet = 100;
printLine intWalletWithdraw(30);
printLine intWalletWithdraw(500);
```

```text
70
stops: line 1: Not enough money
```

Each comparison can have its own reason.

```nl
function withdraw(intBalance, intAmount : > 0 ? fail "Nothing to take" <= intBalance ? fail "Not enough money", intLeft) {
    intLeft = intBalance - intAmount;
}
intWallet = 100;
intWalletWithdraw(-5, this)Failed(stringWhy) { printLine stringWhy; }
intWalletWithdraw(500, this)Failed(stringWhy) { printLine stringWhy; }
```

```text
Nothing to take
Not enough money
```

One reason can cover several, and the answer can have one too.

```nl
function book(intSeats, intPeople : > 0 <= 8 ? fail "Book for 1 to 8 people", intLeft : >= 0 ? fail "Full") {
    intLeft = intSeats - intPeople;
}
intSeats = 5;
intSeatsBook(9, this)Failed(stringWhy) { printLine stringWhy; }
intSeatsBook(6, this)Failed(stringWhy) { printLine stringWhy; }
```

```text
Book for 1 to 8 people
Full
```

A missing value can still get a default with `??`.

```nl
function withdraw(intBalance, intAmount : <= intBalance ? fail "Not enough money" ?? 10, intLeft) {
    intLeft = intBalance - intAmount;
}
intWallet = 100;
printLine intWalletWithdraw();
intWalletWithdraw(500, this)Failed(stringWhy) { printLine stringWhy; }
```

```text
90
Not enough money
```

A bad value either fails or gets another value.

```nl
function withdraw(intBalance, intAmount : > 0 ? fail "Nothing to take" <= 50 ? 50, intLeft) {
    intLeft = intBalance - intAmount;
}
```

```text
error: line 1: a bad intAmount either fails or gets another value, not both
```

```nl
function withdraw(intBalance, intAmount : > 0 ? fail, intLeft) { intLeft = intBalance - intAmount; }
```

```text
error: line 1: say why, as in ? fail "Not enough money"
```

```nl
function withdraw(intBalance, intAmount : > 0 ?? fail "Say how much", intLeft) { intLeft = intBalance - intAmount; }
```

```text
error: line 1: fail goes after a requirement and one ?, as in intAmount : > 0 ? fail "Nothing to take"
```

### Do something about it

`Failed` runs its block when the call fails. The reason is text, and you choose its name. The
answer keeps the value it had.

```nl
function withdraw(intBalance, intAmount : > 0, intLeft) {
    if(intAmountOver(intBalance)) { fail "Not enough money"; }
    intLeft = intBalance - intAmount;
}
intWallet = 100;
intLeft = intWallet;
intWalletWithdraw(500, intLeft)Failed(stringWhy) { printLine "Could not withdraw: " + stringWhy; }
printLine intLeft;
```

```text
Could not withdraw: Not enough money
100
```

When it doesn't fail, the block is skipped.

```nl
function withdraw(intBalance, intAmount : > 0, intLeft) {
    if(intAmountOver(intBalance)) { fail "Not enough money"; }
    intLeft = intBalance - intAmount;
}
intWallet = 100;
intWalletWithdraw(30, this)Failed(stringWhy) { printLine "Could not withdraw: " + stringWhy; }
printLine intWallet;
```

```text
70
```

A broken requirement is a failure too.

```nl
function withdraw(intBalance, intAmount : > 0, intLeft) {
    if(intAmountOver(intBalance)) { fail "Not enough money"; }
    intLeft = intBalance - intAmount;
}
intWallet = 100;
intWalletWithdraw(-5, this)Failed(stringWhy) { printLine stringWhy; }
printLine intWallet;
```

```text
contract failed: intAmount > 0
100
```

Leave the brackets empty if you don't need the reason.

```nl
function withdraw(intBalance, intAmount : > 0, intLeft) {
    if(intAmountOver(intBalance)) { fail "Not enough money"; }
    intLeft = intBalance - intAmount;
}
intWallet = 100;
intWalletWithdraw(500, this)Failed() { printLine "Nothing taken"; }
printLine intWallet;
```

```text
Nothing taken
100
```

It covers every call on the line, and a lambda after them.

```nl
function withdraw(intBalance, intAmount : > 0, intLeft) {
    if(intAmountOver(intBalance)) { fail "Not enough money"; }
    intLeft = intBalance - intAmount;
}
intWallet = 100;
intWalletWithdraw(30)Withdraw(100, this)Failed(stringWhy) { printLine stringWhy; }
intWalletWithdraw(30)Withdraw(100, intX => printLine intX)Failed(stringWhy) { printLine stringWhy; }
printLine intWallet;
```

```text
Not enough money
Not enough money
100
```

### An answer that is new

If the answer has no value yet, the block has to give it one.

```nl
function withdraw(intBalance, intAmount : > 0, intLeft) {
    if(intAmountOver(intBalance)) { fail "Not enough money"; }
    intLeft = intBalance - intAmount;
}
intWallet = 100;
intWalletWithdraw(500, intLeft)Failed() { intLeft = 0; }
printLine intLeft;
```

```text
0
```

```nl
function withdraw(intBalance, intAmount : > 0, intLeft) {
    if(intAmountOver(intBalance)) { fail "Not enough money"; }
    intLeft = intBalance - intAmount;
}
intWallet = 100;
intWalletWithdraw(500, intLeft)Failed(stringWhy) { printLine stringWhy; }
printLine intLeft;
```

```text
error: line 6: intLeft has no value when this fails; give it one above this line or in the Failed block
```

```nl
function withdraw(intBalance, intAmount : > 0, intLeft) {
    if(intAmountOver(intBalance)) { fail "Not enough money"; }
    intLeft = intBalance - intAmount;
}
intWallet = 100;
intWalletWithdraw(500, intLeft)Failed() { printLine intLeft; intLeft = 0; }
printLine intLeft;
```

```text
error: line 6: intLeft has no value yet, because the call failed
```

### Use another value

`Or` gives the value to use when the call fails. It's the same word as for
[a value that may be empty](#7-values-that-may-be-empty).

```nl
function withdraw(intBalance, intAmount : > 0, intLeft) {
    if(intAmountOver(intBalance)) { fail "Not enough money"; }
    intLeft = intBalance - intAmount;
}
intWallet = 100;
printLine intWalletWithdraw(500)Or(0);                // printed
printLine intWalletWithdraw(30)Or(0);                 // it didn't fail
printLine intWalletWithdraw(500)Or(0) + 1;            // in a calculation
printLine intWalletWithdraw(500)Or(50)Withdraw(20);   // then another call
printLine intWallet * 2 | Withdraw(500) | Or(1);      // after |
intWalletWithdraw(500)Or(0, intLeft);                 // into a variable
printLine intLeft;
if(intWalletWithdraw(500)Or(0)Equals(0)) { printLine "nothing left"; }
```

```text
0
70
1
30
1
0
nothing left
```

```nl
function withdraw(intBalance, intAmount : > 0, intLeft) {
    if(intAmountOver(intBalance)) { fail "Not enough money"; }
    intLeft = intBalance - intAmount;
}
intWallet = 100;
intWalletWithdraw(500)Or(0);
```

```text
error: line 6: on its own line Or takes the other value and where the answer goes, as in Or(0, intLeft)
```

### Carry on with the rest

One bad item doesn't have to stop a loop.

```nl
function withdraw(intBalance, intAmount : > 0, intLeft) {
    if(intAmountOver(intBalance)) { fail "Not enough money"; }
    intLeft = intBalance - intAmount;
}
intWallet = 100;
listIntAmounts(30, 500, 20);
listStringProblems();
listIntAmountsEach(intAmount) {
    intWalletWithdraw(intAmount, intWallet)Failed(stringWhy) { listStringProblemsAdd(stringWhy); }
}
printLine intWallet;
printLine listStringProblems;
```

```text
50
[Not enough money]
```

```nl
function withdraw(intBalance, intAmount : > 0, intLeft) {
    if(intAmountOver(intBalance)) { fail "Not enough money"; }
    intLeft = intBalance - intAmount;
}
listIntAmounts(30, 500, 20);
listIntAmountsEach(Withdraw(25)Or(0), printLine);
```

```text
5
475
0
```

### In a function

A failure passes through a function that doesn't handle it.

```nl
function withdraw(intBalance, intAmount : > 0, intLeft) {
    if(intAmountOver(intBalance)) { fail "Not enough money"; }
    intLeft = intBalance - intAmount;
}
intWallet = 100;
function buy(intMoney, intPrice, intLeft) { intMoneyWithdraw(intPrice, intLeft); }
intWalletBuy(500, this)Failed(stringWhy) { printLine stringWhy; }
```

```text
Not enough money
```

Use `fail` in the block to say it in other words, or `return` to give an answer instead.

```nl
function withdraw(intBalance, intAmount : > 0, intLeft) {
    if(intAmountOver(intBalance)) { fail "Not enough money"; }
    intLeft = intBalance - intAmount;
}
intWallet = 100;
function buy(intMoney, intPrice, intLeft) {
    intMoneyWithdraw(intPrice, intLeft)Failed(stringWhy) { fail "Could not buy it: " + stringWhy; }
}
function try(intMoney, intPrice, intLeft) {
    intMoneyWithdraw(intPrice, intLeft)Failed() { return intMoney; }
}
intWalletBuy(500, this)Failed(stringWhy) { printLine stringWhy; }
printLine intWalletTry(500);
```

```text
Could not buy it: Not enough money
100
```

A model's own function works the same way.

```nl
model pet {
    stringName; intAge = 1;
    function older(intYears, petOut) {
        if(intYearsUnder(0)) { fail "Pets only get older"; }
        petOut = self;
        petOut.intAge(+intYears);
    }
}
petRex("Rex");
petRex.older(-1, this)Failed(stringWhy) { printLine stringWhy; }
printLine petRex.older(-1)Or(petRex);
petRex.older(2, this)Failed(stringWhy) { printLine stringWhy; }
printLine petRex;
```

```text
Pets only get older
Pet(Name=Rex, Age=1)
Pet(Name=Rex, Age=3)
```

### A checked example that fails

```nl
function withdraw(intBalance, intAmount, intLeft) {
    if(intAmountOver(intBalance)) { fail "Not enough money"; }
    intLeft = intBalance - intAmount;
}
example withdraw(100, 30) = 70;
example withdraw(100, 500) fails;
printLine "examples passed";
```

```text
examples passed
```

### What isn't caught

Dividing by 0, or a number that gets too big, is a mistake in the program. It still stops.

```nl
function share(intTotal, intPeople : >= 0, intEach) { intEach = intTotal / intPeople | Floor; }
intSweets = 10;
printLine intSweetsShare(-1)Or(0);
printLine intSweetsShare(0)Or(0);
```

```text
0
stops: line 1: cannot divide by 0
```

### Mistakes you'll be told about

```nl
function withdraw(intBalance, intAmount : > 0, intLeft) {
    if(intAmountOver(intBalance)) { fail "Not enough money"; }
    intLeft = intBalance - intAmount;
}
intWallet = 100;
intWalletWithdraw(500, this)Failed(stringWhy) { }
printLine intWallet;
```

```text
error: line 6: say what to do when it fails; an empty block would hide the failure
```

```nl
function twice(intN, intOut) { intOut = intN * 2; }
intWallet = 100;
intWalletTwice(this)Failed(stringWhy) { printLine stringWhy; }
```

```text
error: line 3: nothing on this line can fail, so leave out Failed
```

```nl
function twice(intN, intOut) { intOut = intN * 2; }
intWallet = 100;
printLine intWalletTwice()Or(0);
```

```text
error: line 3: the call before Or always gives a value, so leave out Or
```

```nl
function withdraw(intBalance, intAmount : > 0, intLeft) {
    if(intAmountOver(intBalance)) { fail "Not enough money"; }
    intLeft = intBalance - intAmount;
}
intWallet = 100;
printLine intWalletWithdraw(500)Failed(stringWhy) { printLine stringWhy; }
```

```text
error: line 6: Failed goes after a call on its own line, as in intWalletWithdraw(500, intLeft)Failed(stringWhy) { ... }
```

```nl
fail "Not enough money";
```

```text
error: line 1: fail only works inside a function
```

```nl
function check(intN, intOut) { fail; }
```

```text
error: line 1: say why, as in fail "Not enough money";
```

```nl
function check(intN, intOut) { fail "no"; intOut = 1; }
```

```text
error: line 1: this never runs, because fail stops the function
```

## 18. Checked examples

Write what a function should give next to it. A wrong one stops everything.

```nl
function pay(intBalance : > 0, intAmount : > 0 <= intBalance, intResult) {
    intResult = intBalance - intAmount;
}
example pay(500, 100) = 400;
example pay(100, 500) fails;
printLine "examples passed";
```

```text
examples passed
```

```nl
function pay(intBalance, intAmount, intResult) { intResult = intBalance + intAmount; }
example pay(500, 100) = 400;
```

```text
error: line 2: example pay(500, 100) gave 600, expected 400
```

## 19. Enums

An enum is a fixed set of choices. The first one is the default.

```nl
enum size { Small, Medium, Large }
sizeShirt;
printLine sizeShirt;
sizeShirt = size.Large;
printLine sizeShirt;
if(sizeShirtEquals(size.Large)) { printLine "large"; } else { printLine "not large"; }
```

```text
Small
Large
large
```

An `if` on an enum must cover every choice or have an `else`. When someone adds a
choice, every `if` that forgot it is reported.

```nl
enum size { Small, Medium, Large }
sizeShirt = size.Medium;
if(sizeShirtEquals(size.Small)) { printLine 10; }
elseIf(sizeShirtEquals(size.Medium)) { printLine 12; }
elseIf(sizeShirtEquals(size.Large)) { printLine 15; }
```

```text
12
```

```nl
enum size { Small, Medium, Large }
sizeShirt = size.Medium;
if(sizeShirtEquals(size.Small)) { printLine 10; }
elseIf(sizeShirtEquals(size.Medium)) { printLine 12; }
```

```text
error: line 3: incomplete enum cases for sizeShirt: add size.Large or an explicit else
```

```nl
enum size { Small, Medium, Large }
sizeShirt = size.Huge;
printLine sizeShirt;
```

```text
error: line 2: unknown member 'size.Huge' of enum size
```

A choice may also be empty, with the same `?` as numbers and text:

```nl
enum size { Small, Medium, Large }
size?Shirt;
printLine size?ShirtOr(size.Medium);
size?Shirt = size.Large;
if(size?ShirtHasValue()) { printLine size?Shirt; }
```

```text
Medium
Large
```

## 20. Models

A model groups values. Fields with a default can be left out.

```nl
model pet { stringName; intAge = 1; string?Owner; }
petFirst("Rex", 3, "Ann");
petSecond("Tom");
printLine petFirst;
printLine petSecond;
printLine petFirst.stringName;
```

```text
Pet(Name=Rex, Age=3, Owner=Ann)
Pet(Name=Tom, Age=1, Owner=null)
Rex
```

Fields work like variables.

```nl
model pet { stringName; intAge = 1; string?Owner; }
petFirst("Rex");
petFirst.intAge = 4;
petFirst.intAge(+1);
printLine petFirst.intAge;
petFirst.stringName(+" the dog");
printLine petFirst.stringName;
if(petFirst.intAgeOver(3)) { printLine "grown up"; }
if(petFirst.string?OwnerHasValue()) { printLine petFirst.string?Owner; } else { printLine "no owner"; }
```

```text
5
Rex the dog
grown up
no owner
```

Setting one model to another copies it.

```nl
model pet { stringName; }
petFirst("Rex");
petSecond = petFirst;
if(petFirstEquals(petSecond)) { printLine "same"; }
petSecond.stringName = "Tom";
printLine petFirst.stringName;
```

```text
same
Rex
```

### Rules for a field

A field can say what its value must be. After `:` you write what must be true, and after `? fail`
what to say when it isn't, the same as for a [function's inputs](#16-requirements-and-defaults).

```nl
model tool {
    stringName;
    intFlutes : > 0 ? fail "A tool needs flutes";
}
toolMill("Mill", 4);
printLine toolMill;
toolBad("Drill", 0);
printLine toolBad;
```

```text
Tool(Name=Mill, Flutes=4)
stops: line 7: A tool needs flutes
```

The rule is checked every time a `tool` is made or changed, so a wrong one never exists. When a
change fails, the field keeps the value it had. `Failed` handles it like any other failure:

```nl
model tool { stringName; intFlutes : > 0 ? fail "A tool needs flutes"; }
toolMill("Mill", 4);
toolMill.intFlutes = 0 Failed(stringWhy) { printLine stringWhy; }
toolMill.intFlutes(-5)Failed(stringWhy) { printLine stringWhy; }
printLine toolMill.intFlutes;
intNew = 0;
toolNew("Drill", intNew)Failed(stringWhy) { toolNew = toolMill; }
printLine toolNew;
```

```text
A tool needs flutes
A tool needs flutes
4
Tool(Name=Mill, Flutes=4)
```

An answer that goes into the field is checked too.

```nl
model wallet { intAmount : >= 0 ? fail "Not enough money"; }
function less(intHave, intTake, intLeft) { intLeft = intHave - intTake; }
walletMine(100);
walletMine.intAmountLess(30, this);
walletMine.intAmountLess(500, this)Failed(stringWhy) { printLine stringWhy; }
printLine walletMine;
```

```text
Not enough money
Wallet(Amount=70)
```

One reason can cover several comparisons, and each can have its own. Without a reason it says which
rule was broken.

```nl
model tool {
    intFlutes : > 0 <= 12 ? fail "1 to 12 flutes";
    doubleSize : > 0 ? fail "Too thin" < 50 ? fail "Too thick";
    intSlot : >= 1;
}
toolA(2, 6, 1);
toolA.intFlutes = 20 Failed(stringWhy) { printLine stringWhy; }
toolA.doubleSize = 0 Failed(stringWhy) { printLine stringWhy; }
toolA.doubleSize = 60 Failed(stringWhy) { printLine stringWhy; }
toolA.intSlot = 0 Failed(stringWhy) { printLine stringWhy; }
printLine toolA;
```

```text
1 to 12 flutes
Too thin
Too thick
contract failed: intSlot >= 1
Tool(Flutes=2, Size=6, Slot=1)
```

The default comes first, then the rule. A field that may be empty is only checked when it has a value.

```nl
model tool { stringName; intFlutes = 2 : > 0; int?Life : >= 5 ? fail "Too short a life"; }
toolA("Mill");
printLine toolA;
toolA.int?Life = 3 Failed(stringWhy) { printLine stringWhy; }
```

```text
Tool(Name=Mill, Flutes=2, Life=null)
Too short a life
```

JSON follows the rules as well, and the reason says where:

```nl
model tool { stringName; intFlutes : > 0 ? fail "A tool needs flutes"; }
stringBody = '[{"name": "Mill", "flutes": 4}, {"name": "Drill", "flutes": 0}]';
listToolAll;
stringBodyFromJson(listToolAll)Failed(stringWhy) { printLine stringWhy; }
```

```text
"[1].flutes": A tool needs flutes
```

When an empty one would break a rule, you have to give the values:

```nl
model tool { stringName; intFlutes : > 0; }
toolA;
printLine toolA;
```

```text
error: line 2: a tool cannot start empty, because intFlutes > 0; give its values, as in toolA(...)
```

A function that makes one does that before anything else:

```nl
model tool { stringName; intFlutes : > 0; }
function drill(intFlutes, toolOut) { toolOut("Drill", intFlutes); }
intTwo = 2;
printLine intTwoDrill();
```

```text
Tool(Name=Drill, Flutes=2)
```

```nl
model tool { stringName; intFlutes : > 0; }
function drill(intFlutes, toolOut) { toolOut.intFlutes = intFlutes; }
```

```text
error: line 2: not every path sets toolOut, and a tool cannot stay empty, because intFlutes > 0
```

```nl
model tool { stringName; intFlutes : > 0; }
function drill(intFlutes, toolOut) { toolOut.stringName = "Drill"; toolOut("Drill", intFlutes); }
```

```text
error: line 2: toolOut has no value yet; give all its values first, as in toolOut(...)
```

What you'll be told about:

```nl
model tool { intFlutes = 0 : > 0; }
```

```text
error: line 1: the default of intFlutes breaks its own rule (contract failed: intFlutes > 0)
```

```nl
model tool { intFlutes : > 0 = 2; }
```

```text
error: line 1: put the default first, as in intFlutes = ... : > 0
```

```nl
model tool { intFlutes : > 0 ? 2; }
```

```text
error: line 1: a bad intFlutes always fails; give a default with = before the rule
```

```nl
model tool { stringName : > 0; }
```

```text
error: line 1: a rule compares a number, so stringName cannot have one
```

```nl
model range { intLow; intHigh : > intLow; }
```

```text
error: line 1: a field's rule compares with a number, not with intLow
```

```nl
model pet { stringName; }
petRex("Rex")Failed(stringWhy) { petRex("Tom"); printLine stringWhy; }
printLine petRex;
```

```text
error: line 2: nothing on this line can fail, so leave out Failed
```

### Functions in a model

Inside, the model is called `self`. It is a copy, so give back a changed one. Call the
function with a dot and a small letter, just as it is written.

```nl
model pet {
    stringName; intAge = 1;
    function older(intYears, petOut) {
        petOut = self;
        petOut.intAge(+intYears);
    }
    function label(stringOut) { stringOut(self.stringName, +", ", +self.intAge); }
}
petRex("Rex", 3);
printLine petRex.label();
printLine petRex.older(2).label();
petRex.older(1, this);
printLine petRex.label();
```

```text
Rex, 3
Rex, 5
Rex, 4
```

A dot and a small letter always means the model's own function. Everything else has a
capital and no dot, also in a chain.

```nl
function shout(stringText, stringOut) { stringOut = stringText + "!"; }
model pet {
    stringName; intAge;
    function older(petOut) { petOut = self; petOut.intAge(+1); }
    function label(stringOut) { stringOut(self.stringName, +" ", +self.intAge); }
}
petRex("Rex", 3);
printLine petRex.older().label()Shout();
```

```text
Rex 4!
```

```nl
model pet { stringName; function label(stringOut) { stringOut = self.stringName; } }
petRex("Rex");
printLine petRex.Label();
```

```text
error: line 3: write .label(...) with a small letter, because it is pet's own function
```

```nl
model pet { stringName; function label(stringOut) { stringOut = self.stringName; } }
petRex("Rex");
printLine petRex.label().Length();
```

```text
error: line 3: write Length without a dot, because it is not string's own function
```

`self` needs no type, because it can only be one thing. Don't use `this` for the model:
`this` is the item of a loop.

```nl
model team {
    listStringNames;
    function hello(stringGreeting, listStringOut) {
        self.listStringNamesEach(stringName => stringGreeting + stringName, listStringOut);
    }
}
teamRed;
teamRed.listStringNamesAdd("Ann");
teamRed.listStringNamesAdd("Bob");
teamRed.hello("Hi ", listStringLines);
printLine listStringLines;
```

```text
[Hi Ann, Hi Bob]
```

```nl
model pet { stringName; function label(stringOut) { stringOut = petSelf.stringName; } }
```

```text
error: line 1: write self.stringName instead of petSelf.stringName
```

```nl
model pet { stringName; function label(stringOut) { stringOut = this.stringName; } }
```

```text
error: line 1: write self.stringName; this is the item of a loop
```

```nl
printLine self.stringName;
```

```text
error: line 1: self only works in a function of a model
```

### Private functions

A function that only helps the others is `private`:

```nl
model wallet {
    intAmount;

    private function fee(intOut) { intOut = self.intAmount / 100 | Floor; }

    function pay(intPrice, walletOut) {
        walletOut = self;
        walletOut.intAmount = self.intAmount - intPrice - self.fee();
    }
}
walletAnn(500);
printLine walletAnn.pay(100);
```

```text
Wallet(Amount=395)
```

Only the model itself can use it, so you can change it later without breaking anything else:

```nl
model wallet {
    intAmount;
    private function fee(intOut) { intOut = self.intAmount / 100 | Floor; }
}
walletAnn(500);
printLine walletAnn.fee();
```

```text
error: line 6: fee is private, so only the functions of wallet can use it
```

At the top of a file it is for that file only. Another file that says `using` gets the rest:

```nl
using helpers;
intAll = 8;
printLine intAllQuarter();
```

```text
2
```
 Here `half` is private to
[helpers.nl](../helpers.nl):

```nl
using helpers;
intAll = 8;
printLine intAllHalf();
```

```text
error: line 3: half is private to helpers.nl
```

Everything else is public, so there is no word for that:

```nl
public function twice(intOne, intOut) { intOut = intOne * 2; }
```

```text
error: line 1: leave out public; a function is public unless it says private
```

And NameLang has no models that build on another, which is what `protected` is for:

```nl
protected function twice(intOne, intOut) { intOut = intOne * 2; }
```

```text
error: line 1: write private; protected is for models that build on another, and NL has none
```

A field can't be private:

```nl
model wallet { private intAmount; }
```

```text
error: line 1: only a function can be private
```

And a function that an [interface](#21-interfaces) needs can't be either:

```nl
interface priced { function price(intOut); }
model tool implements priced { intCost; private function price(intOut) { intOut = self.intCost; } }
```

```text
error: line 2: priced needs price, so it cannot be private
```

### Models in models, and lists of them

```nl
model point { doubleX; doubleY; }
model line { pointFrom; pointTo; listPointMarks; }
pointStart(1, 2);
lineEdge(pointStart, pointStart);
lineEdge.pointTo.doubleX(+5);
lineEdge.listPointMarksAdd(lineEdge.pointTo);
printLine lineEdge.pointTo.doubleX;
printLine pointStart.doubleX;
printLine lineEdge.listPointMarksLength();
```

```text
6
1
1
```

```nl
model pet { stringName; intAge; }
petRex("Rex", 3);
petTom("Tom", 5);
listPetAll(petRex, petTom);
listPetAllEach(printLine this.stringName);
listPetAllEach(petOne => petOne.intAge, listIntAges);
printLine listIntAges;
```

```text
Rex
Tom
[3, 5]
```

A model with a double or a list can't use `Equals`. Compare the fields you mean.

```nl
model point { doubleX; }
pointA(1);
pointB(1);
if(pointAEquals(pointB)) { printLine "same"; }
```

```text
error: line 4: a double is rarely exact, so use Near(value, 0.001), Over or Under
```

### A model from JSON

JSON is the text that web pages and other programs send. `FromJson` fills a model from it:

```nl
enum size { Small, Large }
model order { stringName; intCount = 1; size?Box; boolGift = false; }
stringBody = '{"name": "Ann", "count": 3, "box": "large"}';
stringBodyFromJson(orderNew);
printLine orderNew;
```

```text
Order(Name=Ann, Count=3, Box=Large, Gift=false)
```

The model says what is allowed, so there is nothing else to check:

| In the model | In the JSON |
| --- | --- |
| `stringName;` | must be there |
| `intCount = 1;` | may be left out, and is then 1 |
| `size?Box;` | may be left out or `null`, and is then empty |
| `ToolId` in a name | `tool_id`, `toolId` or `ToolId`: capitals and `_` don't matter |

Anything else fails, and says what is wrong. Handle it like any other call that can
[fail](#17-when-something-fails):

```nl
enum size { Small, Large }
model order { stringName; intCount = 1; size?Box; }
function check(stringBody, stringOut) {
    stringOut = "fine";
    stringBodyFromJson(orderNew)Failed(stringWhy) { return stringWhy; }
    if(orderNew.intCountOver(100)) { stringOut = "too many"; }
}
listStringBodies("hello", "[]", "{}", '{"name": 5}', '{"name": "Ann", "count": 1.5}',
    '{"name": "Ann", "box": "huge"}', '{"name": "Ann", "color": "red"}', '{"name": "Ann", "count": 200}');
listStringBodiesEach(Check, printLine);
```

```text
this is not JSON
this JSON must be an object
"Name" is missing
"name" must be text
"count" must be a whole number
"box" must be one of Small, Large
there is no "color" in order; it has Name, Count, Box
too many
```

Without `Failed` the program stops:

```nl
model order { stringName; }
stringBody = "{}";
stringBodyFromJson(orderNew);
printLine orderNew;
```

```text
stops: line 3: "Name" is missing
```

A list works too, and so do models inside models. The message then says which one is wrong:

```nl
model item { stringName; intCount = 1; }
stringBody = '[{"name": "nut"}, {"name": "bolt", "count": 8}]';
stringBodyFromJson(listItemAll);
printLine listItemAll;
stringBad = '[{"name": "nut"}, {"count": 8}]';
stringBadFromJson(listItemAll)Failed(stringWhy) { printLine stringWhy; }
```

```text
[Item(Name=nut, Count=1), Item(Name=bolt, Count=8)]
"[1].Name" is missing
```

It only fills models, lists and [maps](#13-maps), because only they say what to expect:

```nl
stringBody = "5";
stringBodyFromJson(intCount);
printLine intCount;
```

```text
error: line 2: FromJson fills a model, a list or a map, not an int
```

```nl
model cat { stringName; intName; }
stringBody = "{}";
stringBodyFromJson(catNew);
printLine catNew;
```

```text
error: line 3: two fields of cat are called Name, so JSON cannot tell them apart; rename one
```

### A model to JSON

`ToJson` is the way back. It writes a model, with everything in it:

```nl
enum size { Small, Large }
model item { stringName; double?Weight; }
model order { intOrderId; stringName; sizeBox = size.Small; boolGift = false; listItemAll; mapIntStock; }
itemNut("nut", 2.5);
itemBolt("bolt");
orderNew(7, 'Ann "A" Lee');
orderNew.listItemAll(itemNut, itemBolt);
orderNew.mapIntStock("nut", 4);
printLine orderNewToJson();
```

```text
{"order_id": 7, "name": "Ann \"A\" Lee", "box": "Small", "gift": false, "all": [{"name": "nut", "weight": 2.5}, {"name": "bolt", "weight": null}], "stock": {"nut": 4}}
```

| In the model | In the JSON |
| --- | --- |
| `intOrderId` | `"order_id"`: the name without its type, in small letters |
| `double?Weight` without a value | `null` |
| `size.Small` | `"Small"` |
| `mapIntStock` | an object, with the texts of the map as they are |

A list and a map work too. End with a name to keep the text, or carry on after it:

```nl
listStringNames("Ann", "Bob");
printLine listStringNamesToJson();
listStringNamesToJson(stringBody);
printLine stringBody;
mapDoubleSizes("M6", 6.0, "M8", 8.0);
printLine mapDoubleSizesToJson()Length();
stringWords = "one two";
printLine stringWordsSplit(" ")ToJson();
```

```text
["Ann", "Bob"]
["Ann", "Bob"]
18
["one", "two"]
```

What `ToJson` writes, `FromJson` reads back:

```nl
model order { intOrderId; string?Note; }
orderNew(7);
orderNewToJson(stringBody);
stringBodyFromJson(orderSame);
if(orderSameEquals(orderNew)) { printLine "the same"; }
```

```text
the same
```

One text or number is not something to send by itself, so put it in a model:

```nl
intCount = 5;
printLine intCountToJson();
```

```text
error: line 2: ToJson writes a model, a list or a map, not an int
```

## 21. Interfaces

An interface says which functions a model must have. A function can then take any of them.

```nl
interface shape { function area(doubleOut); }
model square implements shape {
    doubleSide;
    function area(doubleOut) { doubleOut = self.doubleSide * self.doubleSide; }
}
model oblong implements shape {
    doubleWidth; doubleHeight;
    function area(doubleOut) { doubleOut = self.doubleWidth * self.doubleHeight; }
}
function paint(intCoats, shapeWall, doubleOut) { doubleOut = shapeWall.area() * intCoats; }
squareSmall(2);
oblongWide(2, 5);
intCoats = 3;
printLine intCoatsPaint(squareSmall);
printLine intCoatsPaint(oblongWide);
```

```text
12
30
```

```nl
interface shape { function area(doubleOut); }
model square implements shape { doubleSide; }
```

```text
error: line 2: square must implement shape.Area with matching parameter types and requirements
```

## 22. Where a variable lives

A variable lives in the `{ }` where it was first set. Blocks inside can use and change it.

```nl
intTotal = 0;
loop(1, 3) { intTotal(+this); }
printLine intTotal;
```

```text
6
```

```nl
loop(1, 3) { intInside = this; printLine intInside; }
printLine intInside;
```

```text
error: line 2: intInside does not exist here
```

`global` makes a variable for the whole program, even from inside a block.

```nl
loop(1, 1) { globalIntCount = 5; }
printLine intCount;
```

```text
5
```

`name::` makes a variable that belongs to an outer loop from inside an inner one. It
starts empty for each pass, so check it first. Setting it to 0 in the outer loop is
usually simpler.

```nl
listIntOrders(5, 20);
listIntPrices(10, 15);
listIntOrdersEach(intOrder) {
    listIntPricesEach() {
        if(thisUnder(intOrder)) { intOrder::intTotal(+this); }
    }
    if(intTotalHasValue()) { printLine intTotal; } else { printLine "nothing"; }
}
```

```text
nothing
25
```

## 23. Other files

Put functions, models and enums you want to share in a file of their own. These use
[lists.nl](../lists.nl).

```nl
using lists;
listIntPrices(5, 12, 20);
listIntPricesKeepOver(10, listIntBig);
printLine listIntBig;
```

```text
[12, 20]
```

Take one function, under a name you choose:

```nl
from lists using keepOver as keepBig;
listIntPrices(5, 12, 20);
listIntPricesKeepBig(10, listIntBig);
printLine listIntBig;
```

```text
[12, 20]
```

`target` says which languages to write. It goes on the first line.

```nl
target csharp, python;
printLine "both";
```

```text
both
```

## 24. .NET

With `target csharp;` a program can use everything in .NET, by the names .NET gives it. The
`using` line says where they are from. Here `File` is from `System.IO`:

```nl csharp
target csharp;
using System.IO;
stringText = File.ReadAllText("examples/prices.txt");
print stringText;
```

```text
Bread, 3
Cake, 12
Tea, 2
```

It becomes `stringText = File.ReadAllText("examples/prices.txt");` in C#, so what you learn here
is .NET itself. The name on the left still tells the type, and it is checked. So is every .NET name:

```nl csharp
target csharp;
using System.IO;
printLine File.ReadAllTxt("examples/prices.txt");
```

```text
error: line 3: File has no ReadAllTxt; did you mean ReadAllText?
```

```nl csharp
target csharp;
using System.IO;
intText = File.ReadAllText("examples/prices.txt");
printLine intText;
```

```text
error: line 3: intText cannot hold a string
```

```nl csharp
target csharp;
using System.IO;
printLine File.ReadAllText(5);
```

```text
error: line 3: File.ReadAllText takes (string path) or (string path, Encoding encoding), not (int)
```

```nl csharp
target csharp;
using System.IO;
netWatch = Stopwatch();
```

```text
error: line 3: there is no Stopwatch in System.IO; add using System.Diagnostics; at the top
```

### Lists, tests and text

What .NET gives is an ordinary value. A list of text is a `listString`, and true or false is a test:

```nl csharp
target csharp;
using System.IO;
listStringLines = File.ReadAllLines("examples/prices.txt");
listStringLinesEach(printLine);
if(File.Exists("examples/prices.txt")) { printLine "found"; }
boolThere = File.Exists("nothing.txt");
printLine boolThere;
```

```text
Bread, 3
Cake, 12
Tea, 2
found
false
```

Text has .NET's names too, after a dot. In an `Each` or a `Where`, so does `this`:

```nl csharp
target csharp;
using System.IO;
listStringLines = File.ReadAllLines("examples/prices.txt");
listStringLinesEach(this.ToUpper(), printLine);
listStringLinesWhere(this.StartsWith("C"), listStringCakes);
printLine listStringCakes;
printLine listStringLinesWhere(File.Exists(this));
stringCode = "7";
printLine stringCode.PadLeft(3, "0");
printLine stringCode.PadLeft(3, "0").Replace("7", "8");
```

```text
BREAD, 3
CAKE, 12
TEA, 2
[Cake, 12]
[]
007
008
```

The dot tells you where a name is from: `.PadLeft()` is .NET's, `Length()` without a dot is NameLang's.

```nl csharp
target csharp;
using System.IO;
printLine File.ReadAllText("examples/prices.txt").Trim().PadLeft(30)Length();
```

```text
30
```

```nl csharp
target csharp;
using System.IO;
printLine File.ReadAllText("examples/prices.txt")PadLeft(30);
```

```text
error: line 3: write .PadLeft with a dot, because it is from .NET
```

### Objects

A name that starts with `net` holds a .NET object. Make one with its type and brackets. There is
no `new`:

```nl csharp
target csharp;
using System;
using System.IO;
netFile = FileInfo("examples/prices.txt");
printLine netFile.Name;
if(netFile.LengthOver(10)) { printLine "more than 10 letters"; }
netDay = DateTime(2030, 1, 31);
printLine netDay.AddDays(1).Month;
printLine netDay.DayOfWeek;
```

```text
prices.txt
more than 10 letters
2
Thursday
```

Some values can be changed, with `=`:

```nl csharp
target csharp;
using System.Text;
netLine = StringBuilder("abc");
netLine.Append("def");
netLine.Length = 4;
printLine netLine.ToString();
```

```text
abcd
```

```nl csharp
target csharp;
using System.IO;
netFile = FileInfo("a.txt");
netFile.Name = "b.txt";
```

```text
error: line 4: netFile.Name cannot be changed
```

An object made in a block belongs to that block:

```nl csharp
target csharp;
using System.IO;
listStringNames("examples/prices.txt", "nothing.txt");
listStringNamesEach() {
    netFile = FileInfo(this);
    printLine netFile.Exists;
}
```

```text
true
false
```

`net` is only for objects. Text and numbers keep their own names:

```nl csharp
target csharp;
using System.IO;
netText = File.ReadAllText("examples/prices.txt");
```

```text
error: line 3: this gives a string, so name it like stringText
```

### Choices, and any number of values

A .NET choice is written with its type, like an enum. `Path.Combine` takes as many values as you give:

```nl csharp
target csharp;
using System;
using System.IO;
if(Environment.GetFolderPath(Environment.SpecialFolder.Desktop)Equals("nowhere")) { printLine "odd"; }
printLine Path.Combine("a", "b", "c").Replace("\", "/");
```

```text
a/b/c
```

### When it may give nothing

.NET says which answers can be empty, so they need a name with `?`, or an `Or`:

```nl csharp
target csharp;
using System;
string?Home = Environment.GetEnvironmentVariable("NOT_SET_ANYWHERE");
printLine string?HomeOr("no home");
printLine Environment.GetEnvironmentVariable("NOT_SET_ANYWHERE")Or("still no home");
```

```text
no home
still no home
```

```nl csharp
target csharp;
using System;
stringHome = Environment.GetEnvironmentVariable("NOT_SET_ANYWHERE");
printLine stringHome;
```

```text
error: line 3: this may give nothing, so name it string?Home, or say what to use instead with Or(...)
```

### When it fails

`Or` and `Failed` work as they do for your own functions:

```nl csharp
target csharp;
using System;
using System.IO;
printLine File.ReadAllText("nothing.txt")Or("no prices");
printLine Int32.Parse("abc")Or(0);
stringText = File.ReadAllText("nothing.txt")Failed() {
    printLine "there is no file";
    stringText = "";
}
printLine stringText;
```

```text
no prices
0
there is no file
```

```nl csharp
target csharp;
using System.IO;
File.Delete("no/such/folder/a.txt")Failed() { printLine "nothing to delete"; }
```

```text
nothing to delete
```

```nl csharp
target csharp;
using System.IO;
netReader = StreamReader("nothing.txt")Failed() { printLine "no file"; }
printLine netReader.ReadToEnd();
```

```text
error: line 3: netReader has no value when this fails; give it one above this line or in the Failed block
```

### Waiting

Some names end in `Async`, and give their answer later. NameLang waits for it, so the next line has it:

```nl csharp
target csharp;
using System.IO;
stringText = File.ReadAllTextAsync("examples/prices.txt");
print stringText;
```

```text
Bread, 3
Cake, 12
Tea, 2
```

### One name instead of all

When two places have the same name, choose one:

```nl csharp
target csharp;
using System.Threading;
using System.Timers;
netTimer = Timer(1000);
```

```text
error: line 4: Timer is in both System.Threading and System.Timers; choose one, as in from System.Threading using Timer;
```

```nl csharp
target csharp;
from System.Timers using Timer;
netTimer = Timer(1000);
printLine netTimer.Interval;
```

```text
1000
```

```nl csharp
target csharp;
from System.IO using File as Disk;
printLine Disk.Exists("nothing.txt");
```

```text
false
```

### Keep your own rules apart

A function cannot use .NET, so what it does depends only on what goes in. Read first, then hand it over:

```nl csharp
target csharp;
using System.IO;
function shout(stringText, stringLoud) { stringLoud = stringText + "!"; }
printLine File.ReadAllText("examples/prices.txt").Trim()Shout();
```

```text
Bread, 3
Cake, 12
Tea, 2!
```

```nl csharp
target csharp;
using System.IO;
function load(stringPath, stringText) { stringText = File.ReadAllText(stringPath); }
```

```text
error: line 3: 'File.ReadAllText' is not allowed in a function
```

Put functions like these in a file of their own, without a `target`, and any target can use them.

Printing stays NameLang's:

```nl csharp
target csharp;
using System;
Console.WriteLine("hello");
```

```text
error: line 3: use printLine instead of Console.WriteLine
```

.NET is only there in C#:

```nl
using System.IO;
```

```text
error: line 1: System.IO is part of .NET, so start the file with target csharp;
```

Not there yet: types in `< >`, events, lists of objects, and packages from NuGet.

## 25. Python only

With `target python;` a program can use Python libraries. A name that starts with `py`
holds anything a library gives.

```nl python
target python;
using math;
from datetime using date as day;
doubleRoot = math.sqrt(16.0);
printLine doubleRoot;
pyDay = day(2030, 1, 31);
intMonth = pyDay.month;
printLine intMonth;
```

```text
4
1
```

`Failed` and `Or` work after a library call, as they do for .NET:

```nl python
target python;
using json;
intCount = json.loads("oops")Or(0);
printLine intCount;
pyData = json.loads("{bad")Failed() {
    printLine "using an empty list";
    pyData = json.loads("[]");
}
printLine pyData;
```

```text
0
using an empty list
[]
```

```nl python
target python;
using json;
pyData = json.loads("{bad")Failed() { printLine "bad"; }
printLine pyData;
```

```text
error: line 3: pyData has no value when this fails; give it one above this line or in the Failed block
```

### A database

A `database` holds SQL, the language databases already use. Its tables come first. Each function
under them is one question or change: the name line is NameLang, and between the `{ }` is SQL.

```nl python
target python;
database shop {
    CREATE TABLE IF NOT EXISTS tools (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, size REAL);

    function add(stringName, doubleSize, intId) {
        INSERT INTO tools (name, size) VALUES (:stringName, :doubleSize) RETURNING id;
    }

    function biggerThan(doubleSize, listToolAll) {
        SELECT id, name, size FROM tools WHERE size > :doubleSize ORDER BY size;
    }
}

shopMain(":memory:");
shopMain.add("End mill", 10, intMill);
shopMain.add("Drill", 8.5, intDrill);
shopMain.biggerThan(5, listToolAll);
listToolAllEach(printLine);
```

```text
Tool(Id=2, Name=Drill, Size=8.5)
Tool(Id=1, Name=End mill, Size=10)
```

`shopMain("shop.db")` keeps everything in that file, and makes it when it isn't there yet. `":memory:"`
keeps it only while the program runs, which is handy for trying things.

`:stringName` is the input with that name. A value only ever goes in this way, so text somebody
typed is never read as SQL:

```nl python
target python;
database shop {
    CREATE TABLE IF NOT EXISTS tools (name TEXT);
    function add(stringName, null) { INSERT INTO tools VALUES (:stringName); }
    function count(stringName, intCount) { SELECT COUNT(*) FROM tools WHERE name = :stringName; }
}
shopMain(":memory:");
shopMain.add("Drill");
printLine shopMain.count("Drill");
printLine shopMain.count("x' OR 1=1 --");
```

```text
1
0
```

**What comes back** depends on the last name:

| The last name | What you get |
| --- | --- |
| `listToolAll` | a `tool` for each row |
| `toolOut` | the one row. It fails when there is no row, or more than one |
| `tool?Found` | the one row, or nothing. Only between other lines, with `self.sql` |
| `intCount`, `stringName` | the one value |
| `listStringNames` | one value for each row |
| an `int`, when the SQL gives no rows | how many rows it changed |
| `null`, when the SQL gives no rows | nothing |

**What a row holds** comes from the SQL. You never write it down a second time. `listToolAll` makes a type `tool`
with a field for each column. A plain column gets its type from the table. A column that isn't `NOT NULL` may be empty,
so it gets a `?`, as in `double?Size`:

```nl python
target python;
database shop {
    CREATE TABLE IF NOT EXISTS tools (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, size REAL);
    function add(stringName, doubleSize, null) { INSERT INTO tools (name, size) VALUES (:stringName, :doubleSize); }
    function all(listToolAll) { SELECT id, name, size FROM tools ORDER BY name; }
}
shopMain(":memory:");
shopMain.add("Drill", 8.5);
shopMain.add("End mill", 10);
shopMain.all()Each(toolOne) { printLine toolOne.stringName; printLine toolOne.double?SizeOr(0); }
```

```text
Drill
8.5
End mill
10
```

The table can't know the type of something you calculate. Say it in the name, after `AS`:

```nl python
target python;
database shop {
    CREATE TABLE IF NOT EXISTS tools (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, size REAL);
    function add(stringName, doubleSize, null) { INSERT INTO tools (name, size) VALUES (:stringName, :doubleSize); }
    function summary(sizesOut) { SELECT COUNT(*) AS intTotal, MAX(size) AS double?Biggest FROM tools; }
}
shopMain(":memory:");
shopMain.add("Drill", 8.5);
shopMain.add("End mill", 10);
shopMain.summary(sizesNow);
printLine sizesNow.intTotal;
printLine sizesNow.double?BiggestOr(0);
```

```text
2
10
```

Without it you are told what to write:

```nl python
target python;
database shop {
    CREATE TABLE IF NOT EXISTS tools (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, size REAL);
    function summary(sizesOut) { SELECT COUNT(*) FROM tools; }
}
```

```text
error: line 4: say what type COUNT(*) is, as in COUNT(*) AS intTotal
```

`AS` also changes a type, such as a 1 or 0 into true or false. A name without a type only gives the column another name:

```nl python
target python;
database shop {
    CREATE TABLE IF NOT EXISTS tools (name TEXT NOT NULL, sharp INTEGER NOT NULL);
    function add(stringName, null) { INSERT INTO tools VALUES (:stringName, 1); }
    function all(listToolAll) { SELECT name AS title, sharp AS boolSharp FROM tools; }
}
shopMain(":memory:");
shopMain.add("Drill");
printLine shopMain.all();
```

```text
[Tool(Title=Drill, Sharp=true)]
```

A table can use `BOOL`, or an enum of yours, as the type of a column. Then nothing needs `AS`, and a word that isn't
in the enum fails:

```nl python
target python;
enum kind { Mill, Drill }
database shop {
    CREATE TABLE IF NOT EXISTS tools (name TEXT NOT NULL, kind KIND NOT NULL, sharp BOOL NOT NULL);
    function add(stringName, stringKind, null) { INSERT INTO tools VALUES (:stringName, :stringKind, 1); }
    function named(stringName, toolOut) { SELECT * FROM tools WHERE name = :stringName; }
}
shopMain(":memory:");
shopMain.add("Rough", "Mill");
shopMain.add("Odd", "Saw");
shopMain.named("Rough", toolNow);
printLine toolNow;
shopMain.named("Odd", toolNow)Failed(stringWhy) { printLine stringWhy; }
```

```text
Tool(Name=Rough, Kind=Mill, Sharp=true)
"kind" must be one of Mill, Drill
```

One name always means the same fields. Two functions can both give a `tool`, but not two different ones:

```nl python
target python;
database shop {
    CREATE TABLE IF NOT EXISTS tools (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, size REAL);
    function all(listToolAll) { SELECT id, name FROM tools; }
    function names(listToolAll) { SELECT name FROM tools; }
}
```

```text
error: line 5: tool already holds intId, stringName on line 4, and here it would hold stringName; use another name
```

**A plain row** is for use inside one function, where you can see the SQL. Call it `row`, or `listRow` for many.
It has the fields its own `SELECT` asks for:

```nl python
target python;
database shop {
    CREATE TABLE IF NOT EXISTS tools (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, size REAL);
    function add(stringName, doubleSize, null) { INSERT INTO tools (name, size) VALUES (:stringName, :doubleSize); }
    function lines(listStringOut) {
        listStringOut();
        self.sql(listRowTools) { SELECT name, size FROM tools ORDER BY name; }
        listRowToolsEach(rowTool) { stringLine(rowTool.stringName, +": ", +rowTool.double?SizeOr(0)); listStringOutAdd(stringLine); }
    }
}
shopMain(":memory:");
shopMain.add("Drill", 8.5);
shopMain.add("End mill", 10);
shopMain.lines()Each(printLine);
```

```text
Drill: 8.5
End mill: 10
```

**One row, or nothing.** With a `?` there may be no row, as with [any answer](#an-answer-that-may-be-missing). Check it with `HasValue` before you use it:

```nl python
target python;
database shop {
    CREATE TABLE IF NOT EXISTS tools (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, size REAL);
    function add(stringName, doubleSize, null) { INSERT INTO tools (name, size) VALUES (:stringName, :doubleSize); }
    function next(intOut) {
        intOut = 1;
        self.sql(row?Last) { SELECT id FROM tools ORDER BY id DESC LIMIT 1; }
        if(row?LastHasValue()) { intOut = row?Last.intId + 1; }
    }
}
shopMain(":memory:");
printLine shopMain.next();
shopMain.add("Drill", 8.5);
printLine shopMain.next();
```

```text
1
2
```

Without the check it is an error, so nobody can forget the empty case:

```nl python
target python;
database shop {
    CREATE TABLE IF NOT EXISTS tools (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, size REAL);
    function next(intOut) {
        self.sql(row?Last) { SELECT id FROM tools ORDER BY id DESC LIMIT 1; }
        intOut = row?Last.intId + 1;
    }
}
```

```text
error: line 6: row?Last may hold nothing; check row?LastHasValue() before using intId
```

When the whole function is one `SELECT`, the answer can have the `?`. An input with a `?` goes into the table as empty:

```nl python
target python;
database shop {
    CREATE TABLE IF NOT EXISTS tools (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, size REAL);
    function add(stringName, double?Size, null) { INSERT INTO tools (name, size) VALUES (:stringName, :double?Size); }
    function find(stringName, tool?Found) { SELECT * FROM tools WHERE name = :stringName; }
}
shopMain(":memory:");
shopMain.add("Drill", 8.5);
shopMain.add("Saw");
shopMain.find("Saw", tool?Mine);
if(tool?MineHasValue()) { printLine tool?Mine; }
if(shopMain.find("Lathe")HasValue()) { printLine "found"; } else { printLine "no such tool"; }
```

```text
Tool(Id=2, Name=Saw, Size=null)
no such tool
```

A named row and a plain value can have the `?` too:

```nl python
target python;
database shop {
    CREATE TABLE IF NOT EXISTS tools (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, size REAL);
    function add(stringName, doubleSize, null) { INSERT INTO tools (name, size) VALUES (:stringName, :doubleSize); }
    function named(stringName, toolOut) {
        self.sql(tool?Found) { SELECT name, size FROM tools WHERE name = :stringName; }
        if(tool?FoundHasValue()) { return tool?Found; }
        fail "there is no " + stringName;
    }
    function sizeOf(stringName, doubleOut) {
        self.sql(double?Size) { SELECT size FROM tools WHERE name = :stringName; }
        double?SizeOr(0, doubleOut);
    }
}
shopMain(":memory:");
shopMain.add("Drill", 8.5);
shopMain.add("End mill", 10);
shopMain.named("Drill", toolNow);
printLine toolNow;
shopMain.named("Saw", toolNow)Failed(stringWhy) { printLine stringWhy; }
printLine shopMain.sizeOf("Drill");
printLine shopMain.sizeOf("Saw");
```

```text
Tool(Name=Drill, Size=8.5)
there is no Saw
8.5
0
```

A plain row can't leave its function, because outside nobody sees what is in it:

```nl python
target python;
database shop {
    CREATE TABLE IF NOT EXISTS tools (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, size REAL);
    function all(listRowAll) { SELECT id, name FROM tools; }
}
```

```text
error: line 4: a plain row stays inside its function; name what it is, as in listToolAll
```

And asking for something the SQL doesn't give is an error:

```nl python
target python;
database shop {
    CREATE TABLE IF NOT EXISTS tools (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, size REAL);
    function next(intOut) {
        self.sql(rowOne) { SELECT id FROM tools; }
        intOut = rowOne.stringNameLength();
    }
}
```

```text
error: line 6: row has no field 'stringName'
```

You can still write the model yourself. Do that when it needs its own functions or [rules](#rules-for-a-field), or a
list. Then the SQL must fit the model:

```nl python
target python;
enum kind { Mill, Drill }
model tool { stringName; kindOf; boolSharp; listDoubleFeeds; }
database shop {
    CREATE TABLE IF NOT EXISTS tools (name TEXT, of TEXT, sharp INTEGER, feeds TEXT);
    function add(toolNew, null) {
        INSERT INTO tools VALUES (:toolNew.stringName, :toolNew.kindOf, :toolNew.boolSharp, :toolNew.listDoubleFeeds);
    }
    function named(stringName, toolOut) { SELECT * FROM tools WHERE name = :stringName; }
    function names(listStringNames) { SELECT name FROM tools ORDER BY name; }
    function dull(intChanged) { UPDATE tools SET sharp = 0; }
}
shopMain(":memory:");
listDoubleFeeds(100, 250.5);
toolNew("Rough", kind.Mill, true, listDoubleFeeds);
shopMain.add(toolNew);
toolNew.stringName = "Finish";
shopMain.add(toolNew);
printLine shopMain.named("Rough");
printLine shopMain.names();
printLine shopMain.dull();
shopMain.named("Gone", toolNew)Failed(stringWhy) { printLine stringWhy; }
```

```text
Tool(Name=Rough, Of=Mill, Sharp=true, Feeds=[100, 250.5])
[Finish, Rough]
2
there is no such row
```

A model goes in field by field, as in `:toolNew.stringName`. SQL has no true, choices or lists of
its own, so they are kept as 1, as text and as JSON, and come back as they were.

`Together` keeps all of the changes in its block, or none when something fails:

```nl python
target python;
database bank {
    CREATE TABLE IF NOT EXISTS wallets (owner TEXT PRIMARY KEY, amount INTEGER NOT NULL CHECK (amount >= 0));
    function open(stringOwner, intAmount, null) { INSERT INTO wallets VALUES (:stringOwner, :intAmount); }
    function change(stringOwner, intBy, null) { UPDATE wallets SET amount = amount + :intBy WHERE owner = :stringOwner; }
    function amount(stringOwner, intAmount) { SELECT amount FROM wallets WHERE owner = :stringOwner; }
}
function pay(bankMain, stringFrom, stringTo, intAmount, null) {
    bankMainTogether {
        bankMain.change(stringTo, intAmount);
        bankMain.change(stringFrom, -intAmount);
    }
}
bankMain(":memory:");
bankMain.open("Ann", 100);
bankMain.open("Bob", 0);
bankMainPay("Ann", "Bob", 30);
bankMainPay("Ann", "Bob", 500)Failed(stringWhy) { printLine stringWhy; }
printLine bankMain.amount("Ann");
printLine bankMain.amount("Bob");
```

```text
CHECK constraint failed: amount >= 0
70
30
```

The block can have its own `Failed`:

```nl python
target python;
database notes {
    CREATE TABLE IF NOT EXISTS notes (text TEXT UNIQUE);
    function add(stringText, null) { INSERT INTO notes VALUES (:stringText); }
    function count(intCount) { SELECT COUNT(*) FROM notes; }
}
notesMain(":memory:");
notesMainTogether {
    notesMain.add("one");
    notesMain.add("one");
} Failed(stringWhy) { printLine stringWhy; }
printLine notesMain.count();
```

```text
UNIQUE constraint failed: notes.text
0
```

**SQL between other lines.** A function can also hold normal lines, as in a model. Then `self.sql(...) { }`
runs one piece of SQL, and the name in the brackets is where the answer goes. `:intId` is any variable
you have there. `self` is the database, so `self.note(...)` calls another of its functions:

```nl python
target python;
database shop {
    CREATE TABLE IF NOT EXISTS tools (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
    CREATE TABLE IF NOT EXISTS log (what TEXT NOT NULL);

    private function note(stringWhat, null) { INSERT INTO log VALUES (:stringWhat); }

    function add(stringName, intId) {
        stringNameTrim(stringTidy);
        selfTogether {
            self.sql(intId) { INSERT INTO tools (name) VALUES (:stringTidy) RETURNING id; }
            self.note("added " + stringTidy);
        }
    }

    function remove(intId, intChanged) {
        self.sql(intChanged) { DELETE FROM tools WHERE id = :intId; }
        if(intChangedEquals(0)) { fail "there is no such tool"; }
        self.note("removed one");
    }

    function history(listStringAll) { SELECT what FROM log; }
}
shopMain(":memory:");
printLine shopMain.add("  Drill ");
printLine shopMain.remove(1);
printLine shopMain.remove(1)Or(0);
printLine shopMain.history();
```

```text
1
1
0
[added Drill, removed one]
```

SQL that gives nothing back can leave the brackets empty, and `Failed` can come straight after the `}`:

```nl python
target python;
database shop {
    CREATE TABLE IF NOT EXISTS tools (name TEXT UNIQUE, size REAL);
    function add(stringName, stringOut) {
        double?Size;
        stringOut = "added";
        self.sql() { INSERT INTO tools VALUES (:stringName, :double?Size); } Failed(stringWhy) { stringOut = stringWhy; }
    }
}
shopMain(":memory:");
printLine shopMain.add("Drill");
printLine shopMain.add("Drill");
```

```text
added
UNIQUE constraint failed: tools.name
```

SQL that gives rows can't end with `null`:

```nl python
target python;
database shop {
    CREATE TABLE IF NOT EXISTS tools (name TEXT);
    function names(null) { SELECT name FROM tools; }
}
```

```text
error: line 4: names gives rows, so end it with where they go instead of null
```

Rows must go somewhere:

```nl python
target python;
database shop {
    CREATE TABLE IF NOT EXISTS tools (name TEXT);
    function count(intOut) {
        self.sql() { SELECT COUNT(*) FROM tools; }
        intOut = 1;
    }
}
```

```text
error: line 5: this SQL gives rows, so say where they go, as in self.sql(listRowAll) { ... }
```

And the names in it must exist:

```nl python
target python;
database shop {
    CREATE TABLE IF NOT EXISTS tools (name TEXT);
    function has(stringName, boolOut) {
        self.sql(intCount) { SELECT COUNT(*) FROM tools WHERE name = :stringNam; }
        boolOut = intCountOver(0);
    }
}
```

```text
error: line 5: stringNam does not exist here
```

**The SQL is tried on your tables before the program runs**, so a mistake shows while you write it:

```nl python
target python;
model tool { intId; stringName; }
database shop {
    CREATE TABLE IF NOT EXISTS tools (id INTEGER, name TEXT);
    function all(listToolAll) { SELECT id, nme FROM tools; }
}
```

```text
error: line 5: no such column: nme
```

```nl python
target python;
model tool { intId; stringName; }
database shop {
    CREATE TABLE IF NOT EXISTS tools (id INTEGER, name TEXT);
    function all(listToolAll) { SELECT id FROM tools; }
}
```

```text
error: line 5: all has no name column, and every tool needs one
```

```nl python
target python;
database shop {
    CREATE TABLE IF NOT EXISTS tools (id INTEGER, name TEXT);
    function named(stringName, intId) { SELECT id FROM tools WHERE name = :stringNam; }
}
```

```text
error: line 4: :stringNam is not an input of named; it has :stringName
```

```nl python
target python;
database shop {
    CREATE TABLE IF NOT EXISTS tools (id INTEGER, name TEXT);
    function drop(stringName, stringOut) { DELETE FROM tools WHERE name = :stringName; }
}
```

```text
error: line 4: drop gives no rows, only how many it changed, so end it with an int instead of stringOut
```

```nl python
target python;
database shop { CREATE TABLE tools (id INTEGER, name TEXT); }
```

```text
error: line 2: table tools already exists; write IF NOT EXISTS, because this runs every time the file is opened
```

When you build, the SQL goes in a file of its own, `shop.sql`, next to the Python, which reads it from
there. You can open that file in any database program. Change the `.nl` file, not that one: every build writes it again.

Your own Python uses a database like this, with `with shop.together():` for changes that belong together:

```python
from tools import Shop
shop = Shop("shop.db")
print(shop.bigger_than(5))
shop.close()
```

Not there yet: databases in C#, databases other than SQLite, using a `.sql` file you already have, and
changing the tables of a database that is already in use.

### Your own Python

A Python file beside your program is used by its name, like a library. In `examples`,
`shop.py` holds `def with_tax(price): return price * 1.25`:

```nl python
target python;
using examples.shop as shop;
doublePrice = shop.with_tax(100.0);
printLine doublePrice;
```

```text
125
```

If neither exists, you are told:

```nl python
target python;
using shopp;
```

```text
error: line 2: there is no shopp.nl, shopp.py or Python library 'shopp'
```

For the other way around, Python that uses your NameLang, see [projects](#26-projects).

For windows, see the [Tkinter example](../window.nl) and
[WinUI windows](../specification/winui.md).

## 26. Projects

A project is a folder where `.nl` files sit between the files you already have. A `project.nl`
with one line says what to build:

```text
shop/
    project.nl          target python;
    app.py              your Python, web pages and data stay as they are
    pricing.nl          function withDiscount(intPrice, intOut) { ... }
```

`python nl.py build shop` writes a normal Python project in `shop/bin/shop`. There `pricing.nl`
has become `pricing.py`, with the names Python people use:

| NameLang | Python |
| --- | --- |
| `function withDiscount(intPrice, intOut)` | `def with_discount(intPrice: int) -> int` |
| `model orderline { int?OldPrice; }` | `class Orderline`, with `old_price` |
| `enum status { Open }` | `Status.OPEN`, which also works as the text `"Open"` |
| `database shop { }` | `class Shop`, and its SQL in `shop.sql` |
| a function in a model or database | a method of that class |
| `private function check(...)` | `_check` |
| `fail "No price";` | a `Failure`, which is a `ValueError` |

So your Python uses it like any other file: `from pricing import with_discount`. This way an
existing app can move to NameLang one file at a time, with its own tests still running.

- Everything is checked before the first file is written. `python nl.py check shop` only checks.
- A file the app has changed since the last build, such as its database, is kept and named.
- Text and lists that go in are never changed for the caller.
- A `.nl` file may use another one in the same folder: `using pricing;`. In Python that is a normal
  import, `from .pricing import with_discount`. A folder inside the project is a Python package.
- What several files need, such as the check that a number still fits, goes in `nl_helpers.py` beside them.
- A project file holds definitions. It cannot run by itself yet.
- C# projects are not there yet.

## 27. Not there yet

- A field that holds a model and may be empty, such as `pet?Mine` in a model.
- Maps with keys that are not text, and maps inside maps or lists.
- Dates and times, except through .NET or Python.
- Handling `Failed` for a whole `Each(...)` line. Put the call in a block and handle it there.
- Passing a function by its name to a function of your own. `Each` on a list can take one.
- A field rule that compares with another field, or a rule for text.
- Units, such as mm and inches, as separate types.

Ideas being discussed are in [proposals](../specification/proposals.md).
