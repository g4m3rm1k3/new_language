"""Run each program three ways (interpreter, C#, Python). Needs the .NET SDK."""
import json, pathlib, re, subprocess, sys, tempfile
import csharp
from compiler import compile_source
from core.source import LangError
here = pathlib.Path(__file__).resolve().parent
PROJ = ('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType>'
        '<TargetFramework>net8.0</TargetFramework></PropertyGroup></Project>')
def sh(args, data=""):
    return subprocess.run(args, input=data, capture_output=True, text=True)
EXPECTED = {
    "enum else": "fallback\n",
    "explicit actions": "7\n2\n11\n",
    "destination alias": "7\n4\n",
    "tutorial": "Pocket\n62\n50\n",
    "dispatch": "10\n20\n13\n19\n",
    "named scopes": "5\nNo matches\n20\n25\n[10, 15]\n50\n55\n[10, 15, 30]\n999\n45\n",
    "lazy zero and reset": "0\n-1\n0\n",
    "function ownership": "6\n-1\n1\n2\n3\n",
    "nested ownership": "2\n4\n6\n",
    "contracts": "70\n24\n16\n16\n8\n8\n8\n0\n1\nAsk again\nQuit\nContinue\n",
    "invalid sentinel": "-1\n-1\n3\n-1\n-1\n-1\n-1\n",
    "missing sentinel": "-1\n-1\n2\n0\n1\n",
    "fallbacks": "3\n4\n6\n4\n5\nGuest\n",
    "original bound": "5\n",
    "compact checks": "1\n7\n3\n",
    "foobar": "foobar\n",
    "orders": "Bread: 450\nCake: 1200\n1650\n[Cake]\n[Ann!, Bob!, Cy!]\n[Open, Paid]\n",
    "lists": ("[Pet(Name=Rex, Age=3)]\nRex\n4\n[Pet(Name=Rex, Age=3)]\n[Pet(Name=Rex, Age=5)]\n[Rex]\n[Pet(Name=Tom, Age=3)]\n"
              "same\n2\nb\na\n[6, 7]\n[a?, b?]\n[1, 2]\nold\n[Fast]\nfast\n[x]\n[Pet(Name=Rex, Age=3)]\n[]\n"),
    "receipt": "3 x Small = 900 cents\nTotal: 1250 cents\n",
    "starts": "5\n-5\n-3\n-8\n8\n9\nTotal: -8\n7\nab\nab!\n1\n1\n6\n4\n9\nn=3\nyes\n2\n",
    "prices": "1112\n945\n3\n20\n",
    "divide": "3\n-4\n-4\n3\n-2\n2147483647\n-1073741824\n7\n10\nhalf\n",
    "bakery": "2400\n",
    "fizzbuzz": "1\n2\nFizz\n4\nBuzz\nFizz\n7\n8\nFizz\nBuzz\n11\nFizz\n13\n14\nFizzBuzz\n",
    "loop": "11\n12\n21\n22\n1\n2\n3\n2147483646\n2147483647\n6\n1\n3\n10\n",
    "changes": "15\n40\n80\nFizzBuzz!\n9\n6\n3\n1\n3\n7\n-5\n30\n",
    "numbers": (here/"tests/numbers.txt").read_text(),
    "each, where, any and every": (here/"tests/each.txt").read_text(),
    "forty loops": "40\n",
    "failures": (here/"tests/failures.txt").read_text(),
    "split": (here/"tests/split.txt").read_text(),
    "map": (here/"tests/map.txt").read_text(),
    "not": (here/"tests/not.txt").read_text(),
    "rules": (here/"tests/rules.txt").read_text(),
    "text": (here/"tests/text.txt").read_text(encoding="utf-8"),
    "empty": (here/"tests/empty.txt").read_text(encoding="utf-8"),
    "to json": (here/"tests/to_json.txt").read_text(encoding="utf-8"),
    "nothing back": (here/"tests/nothing.txt").read_text(),
    "missing values": (here/"tests/missing.txt").read_text(),
    "json": (here/"tests/json.txt").read_text(encoding="utf-8"),
    "failures example": "Could not withdraw: Not enough money\n100\n0\n70\n50\n[Not enough money]\nIt does not split in two\n",
    "reasons": "none\nlots\n4\nfull\nlots\n4\n",
    "nested": (here/"tests/nested.txt").read_text(),
    "answers": (here/"tests/answers.txt").read_text(),
    "value if": "old timer\nadult\nchild\n-1\n4\n2.5\nBig\n[1, 2, 3]\n[1, 2]\n[0, 2]\nleft: small\n8\n",
    "joined": "either 3\neither 5\nboth 15\neither 15\nset\nnot set\nin\n10\nfunction\n",
    "print": "hi\n7\n-2\n3\n[1, 2]\nTwo\nBox(Wide=4)\n4\nab\nsmall\n1\n2\n7\n",
    "steps": "1\n4\nneg\nvars\nfield\nfunction\n3\n",
    "remainder": "1\n2\n-2\n-1\n0\n0\n7\n2\nover\nunder\ntext\n",
}
FAILURES = {
    "strict input": ("intN : > 0", "intOut", "intOut = intN;", "intN > 0"),
    "null only": ("intN : > 0 ?? 2", "intOut", "intOut = intN;", "intN > 0"),
    "early result": ("intN", "intOut : > 0", "if(thisEquals(0)) { return 0; } return 1;", "intOut > 0"),
    "strict result": ("intN", "intOut : >= 0", "intOut = -1;", "intOut >= 0"),
}
RUNTIME = {
    "explicit sentinel": "contract failed: intBalance > 0",
    "unhandled fail": "Not enough money",
    "bug behind Or": "cannot divide by 0",
    "bug behind Failed": "overflow",
    "remainder by zero": "cannot take a remainder by 0",
    "divide by zero": "cannot divide by 0",
    "sqrt of negative": "square root of a negative",
    "double overflow": "double overflow",
    "double divide by zero": "cannot divide by 0",
    "divmod by zero": "cannot divide by 0",
    "divide overflow": "overflow",
    "within wrong way round": "Within takes the lower value first",
}
CASES = {
 "foobar": ((here/"examples/foobar.nl").read_text(), ""),
 "prices": ((here/"examples/prices.nl").read_text(), ""),
 "divide": ("""
    intM = -7; intR = 7 / 2 | Floor; printLine intR; intR = intM / 2 | Floor; printLine intR; intR = 7 / -2 | Floor; printLine intR;
    intR = intM / -2 | Floor; printLine intR; intR = -6 / 3 | Floor; printLine intR;
    intLow = -2147483647 - 1; intR = (intLow + 1) / -1 | Floor; printLine intR; intR = intLow / 2 | Floor; printLine intR;
    intR = 1 + 2 * 9 / 3 | Floor; printLine intR; intA = 7; intA = intA * 3 / 2 | Floor; printLine intA;
    if(intA(/3)Over(3)) { stringS = "half"; printLine stringS; }
 """, ""),
 "numbers": ((here/"tests/numbers.nl").read_text(), ""),
 "each, where, any and every": ((here/"tests/each.nl").read_text(), ""),
 "forty loops": ("intT = 0; " + "loop(1, 1) { intT(+1); } " * 40 + "printLine intT;", ""),
 "failures": ((here/"tests/failures.nl").read_text(), ""),
 "split": ((here/"tests/split.nl").read_text(), ""),
 "map": ((here/"tests/map.nl").read_text(), ""),
 "not": ((here/"tests/not.nl").read_text(), ""),
 "rules": ((here/"tests/rules.nl").read_text(), ""),
 "text": ((here/"tests/text.nl").read_text(encoding="utf-8"), ""),
 "json": ((here/"tests/json.nl").read_text(encoding="utf-8"), ""),
 "empty": ((here/"tests/empty.nl").read_text(encoding="utf-8"), ""),
 "to json": ((here/"tests/to_json.nl").read_text(encoding="utf-8"), ""),
 "nothing back": ((here/"tests/nothing.nl").read_text(), ""),
 "missing values": ((here/"tests/missing.nl").read_text(), ""),
 "failures example": ((here/"examples/failures.nl").read_text(), ""),
 "reasons": ('''
    interface bag { function take(intN : > 0 <= 5 ? fail "ignored", intOut : >= 0); }
    model box implements bag { intHas = 5; function take(intN : > 0 ? fail "none" <= 5 ? fail "lots", intOut : >= 0 ? fail "full") { intOut = self.intHas - intN; } }
    function use(intN, bagB, intOut) { bagB.take(intN, intOut); }
    boxA; intX = 0;
    boxA.take(0, intX)Failed(stringWhy) { printLine stringWhy; }
    boxA.take(6, intX)Failed(stringWhy) { printLine stringWhy; }
    boxA.take(1, intX)Failed(stringWhy) { printLine stringWhy; } printLine intX;
    boxA.intHas = 2; boxA.take(4, intX)Failed(stringWhy) { printLine stringWhy; }
    intSix = 6; intSixUse(boxA, intX)Failed(stringWhy) { printLine stringWhy; } printLine intX;
 ''', ""),
 "unhandled fail": ('function f(intA, intO) { fail "Not enough money"; } intA = 1; intAF(this); printLine intA;', ""),
 "bug behind Or": ('function f(intA, intB : > -1, intO) { intO = intA / intB | Floor; } intA = 1; printLine intAF(0)Or(9);', ""),
 "bug behind Failed": ('function f(intA, intB : > 0, intO) { intO = intA * intB; } intA = 2147483647; intAF(2, this)Failed() { printLine 1; } printLine intA;', ""),
 "nested": ((here/"tests/nested.nl").read_text(), ""),
 "value if": ("""
    enum size { Small, Big } function twice(intN, intOut) { return if(thisOver(2), this * 2)Else(this); }
    listIntAges(30, 18, 5); listIntAgesEach() { printLine if(thisOver(21), "old timer")ElseIf(thisOver(17), "adult")Else("child"); }
    int?N; printLine if(int?NHasValue(), int?N)Else(-1); int?N = 4;
    printLine if(int?NHasValue() and int?NOver(3), int?N)Else(-1);
    doubleX = if(int?NHasValue(), 5)Else(0.5) / 2; printLine doubleX;
    sizeA = if(doubleXUnder(1), size.Small)Else(size.Big); printLine sizeA;
    listIntA(1, 2); listIntB = if(doubleXOver(1), listIntA)Else(listIntAges); listIntBAdd(3); printLine listIntB; printLine listIntA;
    listIntAEach(intV => if(intVOver(1), intV)Else(0), listIntC); printLine listIntC;
    stringS("left: ", +if(doubleXOver(9), "big")Else("small")); printLine stringS;
    intF = 4; printLine if(intFTwice()Over(7), intFTwice())Else(0);
    """, ""),
 "answers": ((here/"tests/answers.nl").read_text(), ""),
 "sqrt of negative": ("doubleX = -1; doubleXSqrt(doubleY); printLine doubleY;", ""),
 "double overflow": ("doubleX = 1e300; printLine doubleX * doubleX;", ""),
 "double divide by zero": ("doubleX = 1; doubleY = 0; printLine doubleX / doubleY;", ""),
 "divmod by zero": ("intX = 1; intY = 0; intXDivMod(intY, intA, intB); printLine intA;", ""),
 "joined": ("""
    enum size { Small, Big }
    function kind(intX, stringOut) {
        stringOut = "no";
        if(thisOver(0) and intXUnder(10)) { stringOut = "function"; }
    }
    loop(1, 15) {
        if(this(%3)Equals(0) and this(%5)Equals(0)) { stringA("both ", +this); printLine stringA; }
        if(this(%3)Equals(0) or this(%5)Equals(0)) { if(this(%2)Equals(1)) { if(thisUnder(4) or thisEquals(5) or thisOver(14)) {
            stringA("either ", +this); printLine stringA; } } }
    }
    int?N(4); int?M; stringT = "x"; stringTInt(int?M);
    if(int?NHasValue() and int?NOver(3) and int?NUnder(5)) { printLine "set"; }
    if(int?MHasValue() and int?MOver(3)) { printLine "wrong"; } else { printLine "not set"; }
    sizeA = size.Big; intZ = 0;
    if(sizeAEquals(size.Big) and stringTEquals("x")) { printLine "in"; }
    if(intZEquals(0) or intZ(+1)Equals(5)) { printLine 10; } elseIf(intZOver(3) and intZUnder(9)) { printLine 11; }
    intFive = 5; intFiveKind(stringK); printLine stringK;
 """, ""),
 "print": ("""
    enum size { One, Two }
    model box { intWide; }
    printLine"hi"; intA = 7; printLine intA; printLine -2; printLine (intA + 2) / 3; listIntL(1, 2); printLine listIntL;
    sizeS = size.Two; printLine sizeS; boxB(4); printLine boxB; printLine boxB.intWide; printLine "a" + "b";
    if(intAOver(9)) { printLine "large"; } else { printLine "small"; }
    listIntLEach(printLine); int?N(7); if(int?NHasValue()) { printLine int?N; }
 """, ""),
 "divide by zero": ("intA = 5; intB = 0; intC = intA / intB | Round; printLine intC;", ""),
 "within wrong way round": ("intA = 5; intB = 1; if(intAWithin(intA, intB)) { printLine 1; }", ""),
 "divide overflow": ("intA = -2147483647 - 1; intB = -1; intC = intA / intB | Round; printLine intC;", ""),
 "receipt": ((here/"examples/receipt.nl").read_text(), ""),
 "starts": ("""
    model box { intWide; stringTag; }
    intA(5); printLine intA; intB(-5); printLine intB; intC(-5, +2); printLine intC; intC(-5); printLine intC;
    intC2(+intA, +3); printLine intC2; intA(intA, +4); printLine intA;
    stringT("Total: ", +intC); printLine stringT; stringT(7); printLine stringT;
    stringN(+"a", +"b"); printLine stringN; stringN(+"!"); printLine stringN;
    loop(1, 2) { intPass(+1); printLine intPass; }
    listIntL(1, 2, 3); intSum = 0; listIntLEach(intP => intSum(+intP)); printLine intSum;
    int?Q(4); if(int?QHasValue()) { printLine int?Q; }
    boxA; boxA.intWide(9); printLine boxA.intWide; boxA.stringTag("n=", +3); printLine boxA.stringTag;
    if(stringT(+1)Equals("71")) { stringY("yes"); printLine stringY; }
    loop(1, 1, intRow) { intRow::intOwn(1); intRow::intOwn(+1); printLine intOwn; }
 """, ""),
 "orders": ((here/"examples/orders.nl").read_text(), ""),
 "lists": ("""
    enum mode { Slow, Fast }
    model pet { stringName; intAge; }
    function firsts(listPetAll, listPetResult) { listPetAllEach() { listPetResultAdd(this); } }
    petA("Rex", 3); listPetAll(petA); petA.stringName = "Changed"; printLine listPetAll;
    listPetAllEach(petOne) { printLine petOne.stringName; petOne.intAge(+1); printLine petOne.intAge; }
    printLine listPetAll;
    listPetB = listPetAll; listPetBEach(petX => petA, this); petC("Rex", 5); listPetC(petC); printLine listPetC;
    listPetAllEach(petX => petX.stringName, listStringN); printLine listStringN;
    petD("Tom", 3); listPetD(petD); petD.intAge = 9; printLine listPetD;
    if(listStringNEquals(listStringN)) { stringS = "same"; printLine stringS; }
    listStringL("a", "b"); listStringLLength(intN); printLine intN;
    listStringLEach(end, 0, -1, printLine);
    listIntI(1, 2); listIntIEach(intP => intP + 5, this); printLine listIntI;
    listStringLEach(stringX => stringX + "?", this); printLine listStringL;
    listStringTwo("x", "yy"); listStringTwoEach(stringX => 1, listIntOnes); listIntOnesSum(intO);
    listIntM(1); listIntMAdd(intO); printLine listIntM;
    listPetAllEach() { if(this.intAgeOver(2)) { stringT = "old"; printLine stringT; } }
    listModeM(mode.Fast); printLine listModeM;
    listModeMEach() { if(thisEquals(mode.Fast)) { stringT = "fast"; printLine stringT; } else { } }
    loop(1, 1, intRow) { intRow::listStringOwn(); intRow::listStringOwnAdd("x"); printLine listStringOwn; }
    listPetAllFirsts(listPetF); printLine listPetF;
    listStringEmpty; printLine listStringEmpty; listPetBLength(intZ);
 """, ""),
 "bakery": ((here/"examples/bakery.nl").read_text(), ""),
 "fizzbuzz": ("""
    loop(1, 15) {
        stringWord = "";
        if(this(%3)Equals(0)) { stringWord(+"Fizz"); }
        if(this(%5)Equals(0)) { stringWord(+"Buzz"); }
        if(stringWordEquals("")) { printLine this; } else { printLine stringWord; }
    }
 """, ""),
 "loop": ("""
    function sumTo(intN, intOut) { intOut = 0; loop(1, intN) { intOut(+this); } }
    loop(1, 2, intRow) { loop(1, 2) { intCell = intRow * 10 + this; printLine intCell; } }
    loop(5, 1) { printLine this; }
    intEnd = 3;
    loop(1, intEnd) { intEnd = 9; printLine this; this = 100; }
    loop(2147483646, 2147483647) { printLine this; }
    intA = 3; intASumTo(intB); printLine intB;
    loop(1, 2, intRow) { loop(1, this) { intRow::intTotal(+this); } intTotalOr(0, intT); printLine intT; }
    listIntL(10); listIntLEach() { loop(this, this) { printLine this; } }
 """, ""),
 "changes": ("""
    model box { intWide; }
    intAge = 20; intAge(-5); printLine intAge; intAge(+5, *2); printLine intAge; intAge(+intAge); printLine intAge;
    stringWord = "Fizz"; stringWord(+"Buzz", +"!"); printLine stringWord;
    boxA(7); boxA.intWide(+(1 + 1)); printLine boxA.intWide;
    int?N; stringT = "5"; stringTInt(int?N); if(int?NHasValue()) { int?N(+1); printLine int?N; }
    intSum = 0; listIntL(1, 2); listIntLEach(intP => intSum(+intP)); printLine intSum;
    loop(1, 2, intRow) { loop(1, intRow) { intRow::intTotal(+this); } intTotalOr(0, intT); printLine intT; }
    if(intSumUnder(9)) { intSum(+4); } printLine intSum;
    loop(1, 1, intRow) { intRow::intDebt(-5); printLine intDebt; }
    globalIntAll = 10; loop(1, 2) { intAll(+10); } printLine intAll;
 """, ""),
 "steps": ("""
    model box { intWide; }
    function odd(intN, intOut) { intOut = 0; if(this(%2)Equals(1)) { intOut = 1; } }
    loop(1, 1) { printLine this; if(this(+2, *3, %5)Equals(4)) { intR = 4; printLine intR; } }
    intA = 3; intB = 4; intSize = 5;
    if(intA(-5)Under(0)) { stringS = "neg"; printLine stringS; }
    if(intA(+intB, %intSize)Equals(intA - 1)) { stringS = "vars"; printLine stringS; } else { }
    boxA(7);
    if(intA(%2)Equals(0)) { } elseIf(boxA.intWide(*(intA - 1), - -1)Equals(15)) { stringS = "field"; printLine stringS; }
    intAOdd(intO); if(intOEquals(1)) { stringS = "function"; printLine stringS; }
    printLine intA;
 """, ""),
 "remainder": ("""
    intM = -7; intR = 7 % 3; printLine intR; intR = intM % 3; printLine intR;
    intR = 7 % -3; printLine intR; intR = intM % -3; printLine intR; intR = -6 % 3; printLine intR;
    intLow = -2147483647 - 1; intR = intLow % -1; printLine intR;
    intR = 1 + 2 * 5 % 4 * 3; printLine intR; intR = 17 % 10 % 5; printLine intR;
    if(intR(+1)Under(3)) { } elseIf(intR(+1)Over(2)) { stringS = "over"; printLine stringS; } else { }
    if(intR(*2)Under(5)) { stringS = "under"; printLine stringS; }
    stringA = "a"; if(stringA(+"b")Equals("ab")) { stringS = "text"; printLine stringS; }
 """, ""),
 "remainder by zero": ("intA = 5; intB = 0; intC = intA % intB; printLine intC;", ""),
 "enum else": ('enum mode { Fast, Slow } modeA = mode.Slow; '
               'if(modeAEquals(mode.Fast)) { printLine modeA; } '
               'else { stringS = "fallback"; printLine stringS; }', ""),
 "explicit actions": ("""
    function priceAdd(intN,intOut) { intOut = intN + 1; }
    intUnit = 10; intUnitPrice = 5; intAmount = 2;
    intUnitPrice(+intAmount); printLine intUnitPrice; printLine intAmount;
    intUnit.PriceAdd(intAmount); printLine intAmount;
 """, ""),
 "destination alias": ("""
    function debit(intBalance, intAmount, intResult) { intResult = intBalance - intAmount; }
    model wallet { intAmount; }
    intBalance = 10; walletA(3);
    intBalanceDebit(walletA.intAmount,intBalance); printLine intBalance;
    intBalanceDebit(walletA.intAmount,walletA.intAmount); printLine walletA.intAmount;
 """, ""),
 "tutorial": ((here/"tutorial/example.nl").read_text(), ""),
 "dispatch": ("""using planning;
    singleOne; fixtureBatch; intN = 1;
    operationKind;
    intNEstimate(operationKind, singleOne, intT); printLine intT;
    intNEstimate(operation.Profile, fixtureBatch, intT); printLine intT;
    intNEstimate(operation.Pocket, singleOne, intT); printLine intT;
    intNEstimate(operation.Drill, fixtureBatch, intT); printLine intT;
 """, ""),
 "invalid sentinel": ("""
    function choice(intN : > 0 <= 5 ? -1) { return this; }
    function shared(intN : > 0 ??? -1) { return this; }
    function normalize(intN, intOut : > 0 ? -1) { return intN; }
    intA = 0; intAChoice(intD); printLine intD;
    intA = -5; intAChoice(intD); printLine intD;
    intA = 3; intAChoice(intD); printLine intD;
    intA = 6; intAChoice(intD); printLine intD;
    int?B; int?BShared(intD); printLine intD;
    int?B = 0; int?BShared(intD); printLine intD;
    intA = 0; intANormalize(intD); printLine intD;
 """, ""),
 "missing sentinel": ("""
    function checkAmount(intX, intN : > 0 ? 2 ?? -1, intOut) { return intN; }
    function canAfford(intBalance: > 0 ?? -1) {
        if(thisEquals(-1)) { return 0; }
        return 1;
    }
    intA = 10; int?B;
    intACheckAmount(intD); printLine intD;
    intACheckAmount(int?B, intD); printLine intD;
    intACheckAmount(-1, intD); printLine intD;
    int?BCanAfford(intD); printLine intD;
    intACanAfford(intD); printLine intD;
 """, ""),
 "named scopes": ((here/"scopes.nl").read_text(), ""),
 "lazy zero and reset": ("""
    listIntRows(1, 0, 1);
    listIntRowsEach(intRow) {
        if(intRowOver(0)) { intRow::intTotal(+0); }
        intTotalOr(-1, intShown);
        printLine intShown;
    }
 """, ""),
 "function ownership": ("""
    function collect(listIntItems, intOut) {
        listIntItemsEach() { collect::intValue(+this); }
        intValueOr(-1, intOut);
    }
    listIntA(1,2,3); listIntEmpty;
    listIntACollect(intSum); printLine intSum;
    listIntEmptyCollect(intSum); printLine intSum;
    listIntAEach() { printLine this; }
 """, ""),
 "nested ownership": ("""
    function countAll(listIntRows, intOut) {
        listIntRowsEach(intRow) {
            listIntRowsEach(intCol) {
                intRow::intTotal(+intRow);
                countAll::intTotal(+intCol);
            }
            intTotalOr(0, intPartial);
            listIntPartsAdd(intPartial); listIntPartsLength(intSize);
        }
        intTotalOr(0, intOut);
    }
    listIntRows(1,2);
    listIntRowsEach(intRow) {
        listIntRowsEach() { intRow::intTotal(+intRow); }
        if(intTotalHasValue()) { printLine intTotal; }
    }
    listIntRowsCountAll(intN); printLine intN;
 """, ""),
 "compact checks": ("""
    function clip(intX:>0???5, intN:>0<=intX?1??3, intOut) { intOut = intN; }
    function fix(intX, intOut:>=0?7) { intOut = -1; }
    int?A; int?AClip(9, intD); printLine intD;
    intDFix(intD); printLine intD;
    int?AClip(intD); printLine intD;
 """, ""),
 "contracts": ((here/"contracts.nl").read_text(), ""),
 "fallbacks": ("""
    function choose(intX, intN : > 0 ? 3 ?? 4, intOut) { intOut = intN; }
    function safe(intX, intN : > 0 ??? 5, intOut) { intOut = intN; }
    function label(intX, stringName ?? "Guest", stringOut) { stringOut = stringName; }
    intA = 1; int?B;
    intAChoose(-1, intD); printLine intD;
    intAChoose(int?B, intD); printLine intD;
    int?B = 6; intAChoose(int?B, intD); printLine intD;
    intAChoose(intD); printLine intD;
    intASafe(intD); printLine intD;
    intALabel(stringD); printLine stringD;
 """, ""),
 "original bound": ("function copyValue(intX, intOut : <= intX ? 0) { intOut = intX; intX = 0; } "
                    "intA = 5; intACopyValue(intD); printLine intD;", ""),
 **{name: (f"function verify({arg}, {out}) {{ {body} }} intA = 0; intAVerify(intD);", "")
    for name, (arg, out, body, _) in FAILURES.items()},
 "explicit sentinel": ("function canAfford(intBalance: > 0 ?? -1) { if(thisEquals(-1)) { return 0; } return 1; } "
                       "int?A = -1; int?ACanAfford(intD);", ""),
 "demo": ((here/"demo.nl").read_text(), "41\nhello\nquit\n"),
 "demo bad input": ((here/"demo.nl").read_text(), "abc\nquit\n"),
 "scopes": ('stringC; if(stringCEquals("")) { intX = 1; printLine intX; } intX = 2; printLine intX;', ""),
 "global": ('stringC; if(stringCEquals("")) { globalIntAge = 7; } printLine intAge;', ""),
 "add in loop": ('listIntA(1,2); listIntN; listIntAEach(intP => listIntNAdd(intP + 1)); printLine listIntN;', ""),
 "update": ('listIntA(1,2,3); listIntAEach(intV => intV * 3, this); printLine listIntA; listIntAMax(intM); printLine intM;', ""),
 "empty block": ('stringA; if(stringAEquals("")) { } intB = 1; printLine intB;', ""),
 "function": ('function doubled(intN, intOut) { intOut = intN + intN; } '
              'function twice(listIntA, intX, listIntB) { intXDoubled(intY); listIntAEach(intI) { listIntBAdd(intI + intY); } listIntAAdd(9); } '
              'listIntP(1,2); listIntPTwice(5, listIntQ); printLine listIntQ; printLine listIntP; '
              'intZ = 3; if(intZUnder(4)) { intZDoubled(intZ); } printLine intZ;', ""),
 "users": ((here/"users.nl").read_text().replace("target csharp, python;", ""), ""),
 "optional string": ('string?A; string?A = "hi"; if(string?AHasValue()) { printLine string?A; }', ""),
 "model global and function": ('model pet { stringName; int?Legs; function rename(stringNew, petOut) { petOut = self; petOut.stringName = stringNew; } } '
              'petA; if(petAEquals(petA)) { globalPetB("Rex", 4); } petB.rename("Max", petC); printLine petC; printLine petB; printLine petA;', ""),
 **{f"if chain {n}": ((here/"conditions.nl").read_text().replace("target csharp, python;", ""), f"{n}\n")
    for n in ("41", "7", "3", "abc")},
 "mixed chain": ('intA = 1; stringB = "x"; if(intAOver(5)) { printLine intA; } elseIf(stringBEquals("x")) { stringB = "y"; } else { printLine stringB; } printLine stringB;', ""),
 "recheck": ('int?N; stringA = "5"; stringAInt(int?N); if(int?NHasValue()) { printLine int?N; stringAInt(int?N); if(int?NHasValue()) { printLine int?N; } }', ""),
 "whole program": ((here/"program.nl").read_text().replace("target csharp, python;", ""), "41\nquit\n7\n"),
 "prompt from variable": ('stringQ = "Name? "; stringN; stringNRead(stringQ); printLine stringN;', "Ann\n"),
 "strings": ('stringA = "a\\b"; stringA = stringA + "é😀"; printLine stringA; stringALength(intN); printLine intN;', ""),
}
with tempfile.TemporaryDirectory() as d:
    d = pathlib.Path(d); (d/"t.csproj").write_text(PROJ); failed = 0
    (d/"NuGet.config").write_text("<configuration><packageSources><clear /></packageSources></configuration>")
    (d/"planning.nl").write_text((here/"tutorial/planning.nl").read_text())
    for name, (src, data) in CASES.items():
        (d/"t.nl").write_text(src, encoding="utf-8")
        (d/"Program.cs").write_text(compile_source(src, "csharp", d), encoding="utf-8")
        (d/"t.py").write_text(compile_source(src, "python", d), encoding="utf-8")
        b = sh(["dotnet", "build", str(d/"t.csproj"), "-o", str(d/"out"), "--nologo"])
        if b.returncode:
            print("FAIL", name, (b.stdout + b.stderr)[-1500:]); failed += 1; continue
        a = sh([sys.executable, str(here/"namelang.py"), str(d/"t.nl")], data)
        x = sh(["dotnet", str(d/"out"/"t.dll")], data)
        y = sh([sys.executable, str(d/"t.py")], data)
        if name in FAILURES or name in RUNTIME:
            message = RUNTIME.get(name) or "contract failed: " + FAILURES[name][-1]
            ok = all(proc.returncode and message in proc.stderr for proc in (a, x, y))
        else:
            ok = all(not proc.returncode and proc.stdout == EXPECTED.get(name, a.stdout)
                     for proc in (a, x, y))
        failed += not ok
        print("ok  " if ok else "FAIL", name, "" if ok else (a, x, y))
    for name, src in {"missing": "printLine intA;", "null": "int?A; printLine int?A;",
                      "type": 'intA = "x";',
                      "global in function": "function f(intA, intB) { intB = globalIntG; }",
                      "unknown field": 'model u { intA; } uX; printLine uX.intB;',
                      "unknown method": 'model u { intA; } uX; uX.fly(uY);',
                      "wrong type": 'model u { intA; } uX("a");',
                      "reassigned null": 'stringA = "5"; int?N; stringAInt(int?N); if(int?NHasValue()) { stringAInt(int?N); printLine int?N; }',
                      "null after inner if": 'stringA; int?N; stringAInt(int?N); if(int?NHasValue()) { if(stringAEquals("")) { stringAInt(int?N); } printLine int?N; }',
                      "null in loop": 'stringA; int?N; listIntL(1); stringAInt(int?N); if(int?NHasValue()) { listIntLEach(intI) { printLine int?N; stringAInt(int?N); } }',
                      "model replaced": 'model u { string?E; } uA("x"); uB; if(uA.string?EHasValue()) { uA = uB; printLine uA.string?E; }',
                      "bare condition": 'intA; intAOver(1) { }',
                      "lone else": 'else { }',
                      "number as message": 'stringN; stringNRead(5);',
                      "loop with one value": "loop(5) { }",
                      "loop to end": "loop(1, end) { }",
                      "loop over text": 'loop(1, "a") { }',
                      "loop item type": "loop(1, 2, stringA) { }",
                      "loop item after loop": "loop(1, 2, intI) { } printLine intI;",
                      "loop printLine in function": "function f(intA, intB) { loop(1, 2) { printLine this; } }",
                      "loop as a type": "model loop { intA; }",
                      "empty handed on": "int?A; int?B = int?A; printLine int?B;",
                      "empty over a checked one": "int?A; int?B = 1; if(int?BHasValue()) { int?B = int?A; printLine int?B; }",
                      "empty over a checked one in a loop": "listIntL(1); int?A; int?B = 1; if(int?BHasValue()) { listIntLEach(intI) { printLine int?B; int?B = int?A; } }",
                      "empty into a plain name": "int?A; intB = int?A; printLine intB;",
                      "empty into a plain field": "model p { intN; } int?A; pX(int?A); printLine pX;",
                      "null in counted loop": 'stringA; int?N; stringAInt(int?N); if(int?NHasValue()) { loop(1, 2) { printLine int?N; stringAInt(int?N); } }',
                      "remainder by literal zero": "intA = 5 % 0;",
                      "divide by literal zero": "intA = 5 / 0; printLine intA;",
                      "divide step by zero": "intA = 5; intA(/0); printLine intA;",
                      "divide text": 'stringA = "a" / "b"; printLine stringA;',
                      "remainder of text": 'stringA = "a" % "b";',
                      "change before set": "intTotl(+5);",
                      "change out of scope": "loop(1, 2) { intA = 1; } intA(+1);",
                      "number in a text list": 'listStringA("a", 1); printLine listStringA;',
                      "text in a number list": 'listIntA(1); listIntAAdd("a"); printLine listIntA;',
                      "wrong model in a list": "model a { intX; } model b { intX; } bOne; listAAll(bOne); printLine listAAll;",
                      "sum of text": 'listStringA("a"); listStringASum(intB); printLine intB;',
                      "wrong item type": 'listStringA("a"); listStringAEach(intX) { printLine intX; }',
                      "list of unknown type": "listThingA(); printLine listThingA;",
                      "list of an interface": "interface api { function f(intX); } function g(listApiAll, intX) { intX = 1; }",
                      "nullable list": "listString?A;",
                      "list as a type name": "model list { intX; }",
                      "wrong lambda type": 'listStringA("a"); listStringAEach(stringX => 1, listStringB); printLine listStringB;',
                      "wrong update type": 'listStringA("a"); listStringAEach(stringP => 1, this); printLine listStringA;',
                      "mixed lists": 'listStringA("a"); listIntB = listStringA; printLine listIntB;',
                      "start on this": "listIntA(1); listIntAEach() { this(5); } printLine listIntA;",
                      "Each on text": 'stringA = "a"; stringAEach() { }',
                      "multiply nothing": "intA(*5); printLine intA;",
                      "change a field of nothing": "model u { intA; } uX.intA(+1);",
                      "empty parentheses": "intA(); printLine intA;",
                      "two starts": "intA(5, 6); printLine intA;",
                      "start with text": 'intA("x"); printLine intA;',
                      "number in text with =": 'intA = 1; stringB = "n" + intA; printLine stringB;',
                      "list in text": 'listIntA(1); stringB("n", +listIntA); printLine stringB;',
                      "nullable in text": 'int?A; stringB("n", +int?A); printLine stringB;',
                      "text minus": 'stringA("x", -"x"); printLine stringA;',
                      "Add on a number": "intA = 1; intAAdd(5);",
                      "dotted Add on a number": "intA = 1; intA.Add(5);",
                      "change to other type": 'intA = 1; intA(+"x");',
                      "change text by minus": 'stringA = "x"; stringA(-"x");',
                      "change a null": "int?A; int?A(+1);",
                      "change as a value": "intA = 1; intB = intA(+1);",
                      "change in a call": "function f(intX, intY, intZ) { } intA = 1; intAF(intA(+1), intB);",
                      "change without comma": "intA = 1; intA(+2 *3);",
                      "no steps": "intA; if(intA()Equals(5)) { }",
                      "step without operator": "intA; if(intA(%3, 5)Equals(5)) { }",
                      "step by literal zero": "intA; if(intA(+1, %0)Equals(5)) { }",
                      "steps without a test": "intA; if(intA(%3)) { }",
                      "steps before HasValue": "int?A; if(int?A(%3)HasValue()) { }",
                      "steps on a null": "int?A; if(int?A(%3)Equals(0)) { }",
                      "steps one-line": "intA; if(intA(%3)Equals(0, printLine intA));",
                      "steps one-line else": "intA; if(intA(%3)Equals(0)) { } else(printLine intA);",
                      "steps types": 'intA; if(intA(%3)Equals("a")) { }',
                      "steps on text": 'stringA; if(stringA(+"b")Over("a")) { }',
                      "steps on unknown": "if(intA(%3)Equals(0)) { }",
                      "steps outside if": "intA; intA(%3)Equals(0) { }",
                      "calculation without a name": "intA; if(equals(intA % 3, 0)) { }",
                      "printLine in function": "function f(intA, intB) { printLine intA; }"}.items():
        (d/"t.nl").write_text("target csharp, python; " + src)
        c = sh([sys.executable, str(here/"compiler.py"), str(d/"t.nl")])
        failed += c.returncode == 0
        print("ok  " if c.returncode else "FAIL", "rejects", name, "-", c.stderr.strip())

# Modules (all three ways) and Python libraries (interpreter and Python).
def check(label, ok, detail=""):
    global failed
    failed += not ok
    print("ok  " if ok else "FAIL", label, "" if ok else detail)

with tempfile.TemporaryDirectory() as d:
    d = pathlib.Path(d)
    (d/"lists.nl").write_text((here/"lists.nl").read_text())
    (d/"m.nl").write_text("function twice(intA, intB) { intB = intA + intA; } "
                          "function four(intA, intB) { intATwice(intT); intTTwice(intB); } "
                          "model pet { stringName; function hello(stringOut) { stringOut = self.stringName; } }")
    (d/"a.nl").write_text("using b;"); (d/"b.nl").write_text("using a;")
    (d/"run.nl").write_text("print;")
    def both(label, source, want):
        (d/"t.nl").write_text(source)
        x = sh([sys.executable, str(here/"namelang.py"), str(d/"t.nl")])
        (d/"t.py").write_text(compile_source(source, "python", d))
        y = sh([sys.executable, str(d/"t.py")])
        check(label, x.stdout == want and y.stdout == want and not x.returncode, (x, y))
    def rejects(label, source, target="python"):
        try:
            compile_source(source, target, d)
            check("rejects " + label, False)
        except Exception as e:
            check("rejects " + label, type(e).__name__ == "LangError", e)
    for label, source, message in [
        ("model in itself", "model a { aInner; intN; }", "needs a type"),
        ("default on a model field", "model a { intN = 1; } model b { aInner = 5; }", "cannot have a default here"),
        ("missing nested field", "model a { intN = 1; } model b { aInner; } bX; printLine bX.aInner.intM;", "a has no field"),
        ("wrong nested type", "model a { intN = 1; } model b { aInner; } bX(5); printLine bX;", "cannot hold a int"),
        ("wrong item in a list field", "model b { listIntL; } bX; bX.listIntLAdd(\"x\"); printLine bX;", "expected an int"),
        ("equal models with a double", "model a { doubleN = 1; } aX; aY; if(aXEquals(aY)) { printLine 1; }", "use Near"),
        ("equal models with a list", "model a { listIntN; } aX; aY; if(aXEquals(aY)) { printLine 1; }", "compare its fields one by one"),
        ("nested null", "model a { int?N; } model b { aInner; } bX; printLine bX.aInner.int?N;", "may be null"),
        ("null after replacing the inner model", "model a { int?N; } model b { aInner; } bX; aY; if(bX.aInner.int?NHasValue()) { bX.aInner = aY; printLine bX.aInner.int?N; }", "may be null"),
        ("missing nested enum case", "enum e { One, Two } model a { eKind; } aX; if(aX.eKindEquals(e.One)) { printLine 1; }", "add e.Two"),
        ("interface field", "interface i { function f(intOut); } model a { iThing; }", "cannot be a field"),
        ("fraction in an int", "intA = 5 / 2; printLine intA;", "say how to round"),
        ("exact division in an int", "intA = 6 / 2; printLine intA;", "say how to round"),
        ("fraction from a return", "function f(intA) { return this / 2; }", "say how to round"),
        ("fraction in a list", "listIntL(7 / 2); printLine listIntL;", "say how to round"),
        ("dividing an int in place", "intA = 5; intA(/2); printLine intA;", "intA = intA / ... | Round;"),
        ("dividing the item in place", "listIntL(1); listIntLEach() { this(/2); } printLine listIntL;", "this = this / ... | Round;"),
        ("pipe on a name", "intA = 5; printLine intA | Abs;", "as in intAAbs()"),
        ("pipe on this", "loop(1, 2) { printLine this | Abs; }", "as in thisAbs()"),
        ("pipe on an answer", "intA = 5; printLine intAAbs() | Abs;", "without |"),
        ("pipe with empty brackets", "printLine 5 / 2 | Round();", "without brackets"),
        ("pipe in lowercase", "printLine 5 / 2 | round;", "with a capital"),
        ("pipe then a calculation", "printLine 5 / 2 | Round + 1;", "put brackets around it"),
        ("call after brackets", "printLine (5 / 2)Round();", "write | Round after a calculation"),
        ("call after a pipe", "printLine 5 / 2 | AtLeast(1)Round();", "put | before Round"),
        ("pipe to a test", "printLine 5 / 2 | Over(1);", "put an action after |"),
        ("pipe to the wrong type", "printLine 5 / 2 | Length;", "Length does not work on double"),
        ("pipe between tests", "intA = 1; if(intAOver(0) | intAUnder(3)) { printLine intA; }", "write 'or' between two tests"),
        ("pipe going nowhere", "listIntL(1); listIntLEach(intP => intP / 2 | Round);", "say where the answers go"),
        ("double in an int", "intA = 1.5; printLine intA;", "or use Floor or Ceiling"),
        ("double equals", "doubleA = 1; if(doubleAEquals(1)) { printLine 1; }", "use Near"),
        ("steps double equals", "doubleA = 1; if(doubleA(*2)Equals(2)) { printLine 1; }", "use Near"),
        ("double contract equals", "function f(doubleA : == 1, intB) { intB = 1; }", "rarely exact"),
        ("within the wrong way round", "intA = 1; if(intAWithin(5, -2)) { printLine 1; }", "as in Within(-2, 5)"),
        ("within one value", "intA = 1; if(intAWithin(5)) { printLine 1; }", "wrong number of values"),
        ("within on text", 'stringA = "a"; if(stringAWithin(1, 2)) { printLine 1; }', ""),
        ("equals after within", "intA = 1; if(intAWithin(1, 5)) { printLine 1; } elseIf(intAEquals(5)) { printLine 2; }", "never reached"),
        ("within after over", "intA = 1; if(intAOver(1)) { printLine 1; } elseIf(intAWithin(2, 5)) { printLine 2; }", "never reached"),
        ("near without tolerance", "doubleA = 1; if(doubleANear(1)) { printLine 1; }", "wrong number of values"),
        ("bool equals true", "boolA = true; if(boolAEquals(true)) { printLine 1; }", "write boolA"),
        ("bool from an int", "boolA = 1; printLine boolA;", "cannot hold a int"),
        ("bool sum", "boolA = true; printLine boolA + boolA;", "cannot use + on bool"),
        ("bool in brackets", "boolA(true); printLine boolA;", "set a bool with ="),
        ("bool over", "boolA = true; if(boolAOver(0)) { printLine 1; }", "cannot compare bool with int"),
        ("text as a test", "stringA = \"x\"; if(stringA) { printLine 1; }", "needs to end in"),
        ("same divmod answers", "intA = 7; intADivMod(2, intB, intB); printLine intB;", "two different variables"),
        ("divmod on a double", "doubleA = 7; doubleADivMod(2, intB, intC); printLine intB; printLine intC;", "a step starts with"),
        ("text plus double", "stringA = \"x\" + 1.5; printLine stringA;", "to put a number in text"),
        ("huge double", "doubleA = 1e999; printLine doubleA;", "double overflow"),
        ("model called true", "model true { intA; }", "a type name must be"),
        ("old print", "intA = 1; intAPrint();", "write printLine intA;"),
        ("old dotted print", "listIntA(1); listIntA.Print();", "write printLine listIntA;"),
        ("old this print", "loop(1, 2) { thisPrint(); }", "write printLine this;"),
        ('answer with nowhere to go', 'function withdraw(intA, intB, intOut) { intOut = intA - intB; } function big(intA, boolOut) { boolOut = intAOver(5); } intW = 100; intWWithdraw(30);', 'end with where the answer goes'),
        ('answer with =', 'function withdraw(intA, intB, intOut) { intOut = intA - intB; } function big(intA, boolOut) { boolOut = intAOver(5); } intW = 100; intLeft = intWWithdraw(30); printLine intLeft;', 'put the name last'),
        ('bool answer with =', 'function withdraw(intA, intB, intOut) { intOut = intA - intB; } function big(intA, boolOut) { boolOut = intAOver(5); } intW = 100; boolB = intWBig(); printLine boolB;', 'put the name last'),
        ('used answer with a destination', 'function withdraw(intA, intB, intOut) { intOut = intA - intB; } function big(intA, boolOut) { boolOut = intAOver(5); } intW = 100; printLine intWWithdraw(30, intLeft);', 'its answer is used directly'),
        ('chain with nowhere to go', 'function withdraw(intA, intB, intOut) { intOut = intA - intB; } function big(intA, boolOut) { boolOut = intAOver(5); } intW = 100; intWWithdraw(30)Withdraw(20);', 'end with where the answer goes'),
        ('chain to a missing action', 'function withdraw(intA, intB, intOut) { intOut = intA - intB; } function big(intA, boolOut) { boolOut = intAOver(5); } intW = 100; intWWithdraw(30)Foo(20, intLeft);', 'an int has no Foo'),
        ('chain to the wrong type', 'function withdraw(intA, intB, intOut) { intOut = intA - intB; } function big(intA, boolOut) { boolOut = intAOver(5); } intW = 100; intWWithdraw(30)Sqrt(doubleX);', 'an int has no Sqrt'),
        ('answer that is not a test', 'function withdraw(intA, intB, intOut) { intOut = intA - intB; } function big(intA, boolOut) { boolOut = intAOver(5); } intW = 100; if(intWWithdraw(30)) { printLine 1; }', 'follow the answer with a test'),
        ('HasValue on an answer', 'function withdraw(intA, intB, intOut) { intOut = intA - intB; } function big(intA, boolOut) { boolOut = intAOver(5); } intW = 100; if(intWWithdraw(30)HasValue()) { printLine 1; }', 'always has a value'),
        ('bool answer equals true', 'function withdraw(intA, intB, intOut) { intOut = intA - intB; } function big(intA, boolOut) { boolOut = intAOver(5); } intW = 100; if(intWBig()Equals(true)) { printLine 1; }', 'leave out Equals(true)'),
        ('two meanings of this', 'function withdraw(intA, intB, intOut) { intOut = intA - intB; } function big(intA, boolOut) { boolOut = intAOver(5); } intW = 100; loop(1, 3) { intWWithdraw(this, this); }', 'two things'),
        ('this of the wrong type', 'function withdraw(intA, intB, intOut) { intOut = intA - intB; } function big(intA, boolOut) { boolOut = intAOver(5); } intW = 100; intWBig(this);', 'intW cannot hold'),
        ('lambda of the wrong type', 'function withdraw(intA, intB, intOut) { intOut = intA - intB; } function big(intA, boolOut) { boolOut = intAOver(5); } intW = 100; intWWithdraw(3, stringX => printLine stringX);', 'expected a string'),
        ('lambda that does nothing', 'function withdraw(intA, intB, intOut) { intOut = intA - intB; } function big(intA, boolOut) { boolOut = intAOver(5); } intW = 100; intWWithdraw(3, intX => intX);', 'something to run'),
        ('effect as an answer', 'function withdraw(intA, intB, intOut) { intOut = intA - intB; } function big(intA, boolOut) { boolOut = intAOver(5); } intW = 100; listIntL(1); printLine listIntLAdd(3); printLine intW;', 'does not give back one answer'),
        ('test as an answer', 'function withdraw(intA, intB, intOut) { intOut = intA - intB; } function big(intA, boolOut) { boolOut = intAOver(5); } intW = 100; printLine intWOver(3);', 'does not give back one answer'),
        ('two answers as one', 'function withdraw(intA, intB, intOut) { intOut = intA - intB; } function big(intA, boolOut) { boolOut = intAOver(5); } intW = 100; printLine intWDivMod(3);', 'does not give back one answer'),
        ('chain before its function', 'function withdraw(intA, intB, intOut) { intOut = intA - intB; } function big(intA, boolOut) { boolOut = intAOver(5); } intW = 100; printLine intWLater(1)Later(2); function later(intA, intB, intOut) { intOut = intA - intB; }', 'above this line'),
        ('old if', 'intA = 5; ifIntAOver(3) { printLine 1; }', 'put the test in brackets: if(intAOver(...))'),
        ('old elseIf', 'intA = 5; if(intAOver(3)) { } elseIfIntAOver(2) { }', 'put the test in brackets: elseIf(intAOver(...))'),
        ('if with a capital', 'intA = 5; if(IntAOver(3)) { printLine 1; }', 'write intAOver inside if( )'),
        ('if without a test', 'intA = 5; if(true) { printLine 1; }', 'an if needs a test'),
        ('if without a block', 'intA = 5; if(intAOver(3)) printLine 1;', 'follow the test with a { } block'),
        ('if doing something with a comma', 'intA = 5; if(intAOver(3), printLine 1);', 'to do something, write if(...) { ... }'),
        ('capital else after a block', 'intA = 5; if(intAOver(3)) { } Else { }', 'after a } write else'),
        ('small else after a value', 'intA = 5; printLine if(intAOver(3), 1)else(2);', 'after a ) write Else'),
        ('value if without Else', 'intA = 5; printLine if(intAOver(3), 1);', 'end with Else(...)'),
        ('value if with two types', 'intA = 5; printLine if(intAOver(3), 1)Else("x");', 'must have the same type, not int and string'),
        ('value if in a value if', 'intA = 5; printLine if(intAOver(3), 1)Else(if(intAOver(2), 2)Else(3));', 'cannot hold another'),
        ('value if that changes something', 'intA = 5; intB = if(intAOver(1), intA(+1))Else(2); printLine intB;', 'picks a value'),
        ('value if with a fraction', 'intA = 5; intB = if(intAOver(1), 5 / 2)Else(1); printLine intB;', 'say how to round'),
        ('never reached: Over', 'intA = 5; if(intAOver(17)) { } elseIf(intAOver(21)) { }', 'never reached, because intAOver(17)'),
        ('never reached: Under', 'intA = 5; if(intAUnder(17)) { } elseIf(intAUnder(3)) { }', 'never reached'),
        ('never reached: Equals', 'intA = 5; if(intAUnder(17)) { } elseIf(intAEquals(3)) { }', 'never reached'),
        ('never reached: and', 'intA = 5; if(intAOver(1)) { } elseIf(intAOver(4) and intAUnder(9)) { }', 'never reached'),
        ('never reached: or', 'intA = 5; if(intAOver(1) or intAUnder(-9)) { } elseIf(intAUnder(-20)) { }', 'never reached'),
        ('never reached: same test', 'intA = 5; if(intA(%3)Equals(1)) { } elseIf(intA(%3)Equals(1)) { }', 'never reached'),
        ('never reached: remainder', 'intA = 5; if(intA(%3)Equals(0)) { } elseIf(intA(%15)Equals(0)) { }', 'never reached'),
        ('never reached: value if', 'intA = 5; printLine if(intAOver(17), 1)ElseIf(intAOver(21), 2)Else(3);', 'never reached'),
        ('function called else', 'intA = 5; function else(intX, intY) { intY = 1; }', "cannot be called 'else'"),
        ('line of an error without one', 'intA = 5; \nprintLine "n" + intA;', 'line 2: to put a number in text'),
        ('line of an elseIf', 'intA = 5; if(intAOver(9)) { }\nelseIf(stringBOver(2)) { }', 'line 2:'),
        ("each printed in a function", "function f(listIntA, intB) { listIntAEach(printLine); intB = 1; }", "a function cannot print"),
        ('each call with nowhere to go', 'function shout(stringText, stringOut) { stringOut = stringText + "!"; } listStringN("Ann"); listStringNEach(Shout);', 'say where the answers go'),
        ('each call to a missing function', 'function shout(stringText, stringOut) { stringOut = stringText + "!"; } listStringN("Ann"); listStringNEach(Shuot, printLine);', 'a string has no Shuot'),
        ('each call into one value', 'function shout(stringText, stringOut) { stringOut = stringText + "!"; } listStringN("Ann"); listStringNEach(Shout, stringOne);', 'the answers go to a list'),
        ('each call into the wrong list', 'function shout(stringText, stringOut) { stringOut = stringText + "!"; } listStringN("Ann"); listStringNEach(Shout, listIntOne); printLine listIntOne;', 'expected an int'),
        ('each call with too many inputs', 'function shout(stringText, stringOut) { stringOut = stringText + "!"; } listStringN("Ann"); listStringNEach(Shout(1), printLine);', 'takes 0 values'),
        ('each call without a capital', 'function shout(stringText, stringOut) { stringOut = stringText + "!"; } listStringN("Ann"); listStringNEach(shout, printLine);', 'write Shout with a capital'),
        ('old For', 'listIntL(1, 2); listIntLFor(1, 2, 1);', 'write listIntLEach(...) instead of For'),
        ('old ForUpdate', 'listIntL(1, 2); listIntLForUpdate(intP => intP + 1);', 'write listIntLEach(...) instead of ForUpdate'),
        ('lambda with nowhere to go', 'listIntL(1, 2); listIntLEach(intP => intP + 1);', 'say where the answers go'),
        ('this in a lambda', 'listIntL(1, 2); listIntLEach(intP => intP + this, listIntM);', "use intP, the lambda's own name"),
        ('lambda on the wrong type', 'listIntL(1, 2); listIntLEach(stringP => 1, listIntM);', 'must be a plain int'),
        ('lambda that prints into a list', 'listIntL(1, 2); listIntLEach(intP => printLine intP, listIntM);', 'after => give a value'),
        ('lambda into the wrong list', 'listIntL(1, 2); listIntLEach(intP => "x", listIntM); printLine listIntM;', 'expected an int'),
        ('lambda into one value', 'listIntL(1, 2); listIntLEach(intP => intP, intM);', 'the answers go to a list'),
        ('range without a step', 'listIntL(1, 2); listIntLEach(0, 1) { }', 'first, last and step'),
        ('range with step 0', 'listIntL(1, 2); listIntLEach(0, 1, 0) { }', 'the step cannot be 0'),
        ('Each without anything to do', 'listIntL(1, 2); listIntLEach();', 'say what to do with each item'),
        ('Each with a number', 'listIntL(1, 2); listIntLEach(5) { }', 'Each takes a name and a block'),
        ('Each with untilMax', 'listIntL(1, 2); listIntLEach() untilMax(3) { }', 'does not take untilMax'),
        ("each printed on text", "stringA = \"a\"; stringAEach(printLine);", "Each works on lists"),
        ("print nothing", "print;", "print needs a value"),
        ("printLine an assignment", "loop(1, 2) { printLine this = 1; }", "printLine shows one value"),
        ("printLine as a value", "intA = printLine 5;", "statement of its own"),
        ("printLine in a function", "function f(intA, intB) { intB = intA; printLine intB; }", "a function cannot print"),
        ("printLine a missing name", "printLine intA;", "intA"),
        ("printLine unchecked null", "int?A; printLine int?A;", "int?A"),
        ("type called print", "model print { intA; }", "a type name must be"),
        ("&&", "intA = 1; if(intAOver(0) && intAUnder(3)) { printLine intA; }", "write 'and' between two tests"),
        ("||", "intA = 1; if(intAOver(0) || intAUnder(3)) { printLine intA; }", "write 'or' between two tests"),
        ("mixed and with or", "intA = 1; if(intAOver(0) and intAUnder(3) or intAEquals(9)) { printLine intA; }", "do not mix 'and' with 'or'"),
        ("capital after and", "loop(1, 2) { if(thisOver(0) and ThisUnder(3)) { printLine this; } }", "write thisUnder after 'and'"),
        ("if after and", "intA = 1; if(intAOver(0) and ifIntAUnder(3)) { printLine intA; }", "write intAUnder after 'and'"),
        ("half a test", "intA = 1; if(intAEquals(0) or 5) { printLine intA; }", "whole test"),
        ("joined without a block", "intA = 1; if(intAOver(0) and intAUnder(3, printLine this));", "statement of its own"),
        ("joined then a line", "intA = 1; if(intAOver(0) and intAUnder(3)); printLine intA;", "follow the test with a { } block"),
        ("or proves nothing", "int?A; intB = 1; if(int?AHasValue() or intBOver(0)) { printLine int?A; }", "int?A"),
        ("or right side unproven", "int?A; if(int?AHasValue() or int?AOver(0)) { printLine 1; }", "int?A"),
        ("proof ends with the block", "int?A; if(int?AHasValue() and int?AOver(0)) { } printLine int?A;", "int?A"),
        ("joined enum in a chain", "function f(intA, intB) { if(intAOver(1) and intAUnder(5)) { intB = 1; } }", "not every path"),
        ("useless remainder", "loop(1, 3) { if(this(%3, %5)Equals(0)) { printLine this; } }", "%5 changes nothing after %3"),
        ("mixed chain", "loop(1, 3) { if(this(%3)Equals(0)) { printLine 1; } else(printLine this); }", "write else { ... } here")]:
        try:
            compile_source(source, "python", d)
            check("rejects " + label, False)
        except LangError as e:
            check("rejects " + label, message in str(e), e)
    both("remainder of a remainder", "intA = 27; if(intA(%10, %5)Equals(2)) { printLine intA; }", "27\n")
    library = compile_source("model spot { doubleX; intX; } model path { listSpotPlaces; stringName = \"p\"; "
                             "function last(spotExtra, spotOut) { spotOut = spotExtra; } }", "csharp", d, library=True, space="Shop.Logic")
    check("readable C# names", all(part in library for part in (
        "namespace Shop.Logic;", "public record Spot", "public double DoubleX", "public int IntX", "public List<Spot> Places",
        "public string Name", "public Spot Last(Spot spotExtra) => NameLangApi.fn_path_Last(Copy(), spotExtra.Copy());")), library[:900])
    both("each printed with a value", 'model pet { stringName; intAge; } petA("Rex", 3); petB("Tom", 5); listPetAll(petA, petB); '
         'listPetAllEach(printLine this.stringName + "!"); listPetAllEach(print this.intAge * 2); printLine; intX = 10; '
         'listIntL(1, 2); listIntLEach(printLine if(thisOver(1), "big")Else("small")); listIntLEach(printLine this + intX); '
         'listStringS("a"); listStringSEach(printLine thisLength());',
         "Rex!\nTom!\n610\nsmall\nbig\n11\n12\n1\n")
    both("each call", 'function shout(stringText, stringOut) { stringOut = stringText + "!"; }\nfunction withdraw(intA, intB, intOut) { intOut = intA - intB; }\nfunction isBig(intA, boolOut) { boolOut = intAOver(10); }\nmodel pet { stringName; function label(stringOut) { stringOut = "pet " + self.stringName; } }\nlistStringNames("Ann", "Bob");\nlistStringNamesEach(Shout, printLine);\nlistStringNamesEach(Shout, listStringLoud); printLine listStringLoud;\nlistStringNamesEach(Shout()Shout(), print); printLine;\nlistStringNamesEach(Length, listIntSizes); printLine listIntSizes;\nlistStringNamesEach(Shout, this); printLine listStringNames;\nlistIntPrices(5, 12, 20); listIntPricesEach(Withdraw(3), listIntCheaper); printLine listIntCheaper;\nlistIntPricesEach(Withdraw(3)Withdraw(1), printLine); listIntPricesEach(IsBig, listBoolBig); printLine listBoolBig;\npetA("Rex"); listPetAll(petA); listPetAllEach(label, printLine);\nintOff = 2; loop(1, 2) { listIntPricesEach(Withdraw(intOff), this); } printLine listIntPrices;\n',
         'Ann!\nBob!\n[Ann!, Bob!]\nAnn!!Bob!!\n[3, 3]\n[Ann!, Bob!]\n[2, 9, 17]\n1\n8\n16\n[false, true, true]\npet Rex\n[1, 8, 16]\n')
    both("each lambda and range", 'function shout(stringText, stringOut) { stringOut = stringText + "!"; }\nfunction withdraw(intA, intB, intOut) { intOut = intA - intB; }\nfunction dear(listIntItems, listIntOut) { listIntItemsEach(intI => intI * 100, listIntOut); }\nmodel pet { stringName; listIntToys; }\nlistIntPrices(5, 12, 20, 31);\nlistIntPricesEach(intP => intP * 2, listIntDouble); printLine listIntDouble;\nlistIntPricesEach(intP => intP + 1, this); printLine listIntPrices;\nlistIntPricesEach(intP => intP + 0.5, listDoubleHalf); printLine listDoubleHalf;\nlistIntPricesEach(intP => intP * 2, printLine);\nlistIntPricesEach(intP => printLine intP);\nlistIntPricesEach(intP => intPWithdraw(1, intX => print intX)); printLine;\nlistIntPricesEach(end, 0, -1) { print this; print " "; } printLine;\nlistIntPricesEach(end, 0, -1, intP) { print intP; print " "; } printLine;\nlistIntPricesEach(1, 2, 1, printLine);\nlistIntPricesEach(1, end, 2, intP => 0, this); printLine listIntPrices;\nlistIntPricesEach(0, end, 2, Withdraw(1), listIntOdd); printLine listIntOdd;\nintFirst = 1; intStep = 1; listIntPricesEach(intFirst, intFirst + 1, intStep, print this * 10); printLine;\nlistIntCopy; listIntPricesEach(intP => listIntCopyAdd(intP + 1)); printLine listIntCopy;\nlistIntPricesDear(listIntPrices); printLine listIntPrices;\nloop(1, 2, intRow) { listIntCopyEach(intP => intP * intRow, print); } printLine;\npetA("Rex"); petA.listIntToysAdd(4); petA.listIntToysEach(intT => intT + 1, this); printLine petA.listIntToys;\nlistIntPricesEach(intP => if(intPOver(5), "dear")Else("cheap"), listStringL); printLine listStringL;\nlistIntNone; listIntNoneEach(end, 0, -1, printLine); listIntNoneEach(intP => intP, listIntCopy); printLine listIntCopy;\n',
         '[10, 24, 40, 62]\n[6, 13, 21, 32]\n[6.5, 13.5, 21.5, 32.5]\n12\n26\n42\n64\n6\n13\n21\n32\n5122031\n32 21 13 6 \n32 21 13 6 \n13\n21\n[6, 0, 21, 0]\n[5, 20]\n0210\n[7, 1, 22, 1]\n[600, 0, 2100, 0]\n71221142442\n[5]\n[dear, cheap, dear, cheap]\n[]\n')
    both("each printed", 'model pet { stringName; } petA("Rex"); listPetAll(petA); listPetAllEach(printLine); listDoubleD(1, 2.5); '
         'listDoubleDEach(end, 0, -1, print); printLine; loop(1, 2) { listDoubleDEach(end, 0, -1, print); printLine this; } '
         'listIntNone; listIntNoneEach(printLine);', "Pet(Name=Rex)\n2.51\n2.511\n2.512\n")
    both("print and printLine", 'loop(1, 3) { print this; if(thisUnder(3)) { print ", "; } } printLine; print 0.5; print true; '
         'listIntL(1, 2); print listIntL; printLine "end"; printLine; listIntLEach(print); printLine "";',
         "1, 2, 3\n0.5true[1, 2]end\n\n12\n")
    both("block comments", "/* one\n two // x\n*/ intA /* in */ = 1 /**/ + 2; // y /* z\nprintLine intA; /* end */", "3\n")
    both("comment marks in text", 'stringA = "/* a */ // b"; printLine stringA;', "/* a */ // b\n")
    for label, source, line, column, message in [
        ("open comment", "intA = 1;\n  /* oops\nprintLine intA;", 2, 3, "never closed"),
        ("position after comment", "/* a\n b */ intA = $;", 2, 14, "unexpected character")]:
        try:
            compile_source(source, "python", d)
            check(label, False)
        except LangError as e:
            place = e.diagnostic("t.nl")
            check(label, (place["line"], place["column"]) == (line, column) and message in str(e), place)
    both("using", "using m; intA = 2; intAFour(intB); printLine intB;", "8\n")
    both("from using", "from m using four; intA = 2; intAFour(intB); printLine intB;", "8\n")
    both("as", "from m using twice as double; from lists using keepOver; intA = 2; intADouble(intB); printLine intB;", "4\n")
    both("model import", 'from m using pet; petA("Rex"); petA.hello(stringS); printLine stringS;', "Rex\n")
    both("library", "using math; from os.path using basename as base; intA = math.factorial(5); printLine intA; "
         'stringB = base("x/y.txt"); printLine stringB;', "120\ny.txt\n")
    both("handler", "from functools using partial; globalIntCount = 0; handler onTick() { intCount(+1); } "
         "pyTick = partial(onTick); pyTick(); pyTick(); printLine intCount;", "2\n")
    rejects("circle", "using a;")
    rejects("duplicate enum branch", "enum a { One, Two } aX; if(aXEquals(a.One)) {} elseIf(aXEquals(a.One)) {} else {}")
    rejects("incomplete inline enum", "enum a { One, Two } aX; if(aXEquals(a.One)) { printLine aX; }")
    rejects("missing interface guard", "interface api { function f(intX : > 0, intY); } "
            "model item implements api { function f(intX, intY) {} }")
    planning = (here/"tutorial/planning.nl").read_text(encoding="utf-8")
    extended = planning.replace("Pocket, Drill", "Pocket, Drill, Grind")
    (d/"planning.nl").write_text(extended)
    (d/"t.nl").write_text("using planning;")
    for target in ("csharp", "python"):
        report = sh([sys.executable, str(here/"compiler.py"), "--check", str(d/"t.nl"),
                     "--target", target, "--json"])
        issue = json.loads(report.stdout)["diagnostics"][0]
        check("missing Grind in " + target, report.returncode == 1 and issue["code"] == "NL102"
              and "operation.Grind" in issue["message"] and pathlib.Path(issue["file"]) == d/"planning.nl"
              and issue["column"] == 12 and issue["length"] == len("operationKindEquals"), issue)
    x = sh([sys.executable, str(here/"namelang.py"), str(d/"t.nl")])
    check("interpreter rejects missing Grind", x.returncode and "operation.Grind" in x.stderr, x)
    (d/"t.nl").write_text("printLine 1;")
    report = subprocess.run([sys.executable, str(here/"compiler.py"), "--check", str(d/"t.nl"), "--json", "--stdin"],
                            input="using planning;\r\nintA = 5;\r\nprintLine intB;", capture_output=True, text=True)
    issue = json.loads(report.stdout)["diagnostics"][0]
    check("unsaved text", "planning.nl" in issue["file"] or issue["line"] == 3, issue)
    for source, line, message in (("intA = 5\nprintLine intA;", 1, "end this line with ;"), ("function", 1, ""), ("using", 1, ""),
                                  ("from lists using", 1, ""), ("printLine 1;\nprintLine", 2, ""), ("intA = 1;\nprintLine 99999999999;", 2, "overflow")):
        try:
            compile_source(source, "python", d)
            check("half typed: " + source, False)
        except LangError as error:
            found = error.diagnostic("t.nl")
            check("half typed: " + source, found["line"] == line and message in found["message"], found)
    (d/"t.nl").write_text("using math;")
    for target, expected in (("csharp", 1), ("python", 0)):
        report = sh([sys.executable, str(here/"compiler.py"), "--check", str(d/"t.nl"),
                     "--target", target, "--json"])
        check("explicit target " + target, report.returncode == expected and
              json.loads(report.stdout)["ok"] == (expected == 0), report)
    (d/"extras.nl").write_text("function priceAdd(intN,intOut) { intOut = intN + 1; }")
    collision = "using extras;\nintUnitPrice = 5;\n  intUnitPriceAdd(1);"
    rejects("ambiguous imported suffix", collision)
    (d/"t.nl").write_text(collision)
    report = sh([sys.executable, str(here/"compiler.py"), "--check", str(d/"t.nl"), "--json"])
    issue = json.loads(report.stdout)["diagnostics"][0]
    check("ambiguity location", report.returncode == 1 and issue["code"] == "NL101"
          and (issue["line"], issue["column"], issue["length"]) == (3,3,15), issue)
    rejects("unknown enum member", "enum mode { Fast } modeX = mode.Slow;")
    rejects("empty enum", "enum mode {}")
    rejects("duplicate enum member", "enum mode { Fast, Fast }")
    rejects("mixed enums", "enum a { Fast } enum b { Fast } aMode = b.Fast;")
    rejects("missing method", "interface spec { function count(intOut); } model item implements spec {}")
    rejects("wrong method", "interface spec { function count(intOut); } model item implements spec { function count(stringOut) {} }")
    rejects("unknown interface", "model item implements spec { intA; }")
    rejects("unrelated model", "interface spec { function count(intOut); } model item { intA; } function calc(intX, specY, intZ) {} itemA; intX; intXCalc(itemA,intN);")
    rejects("return outside function", "return 0;")
    rejects("wrong return type", 'function check(intX) { return "yes"; }')
    rejects("unknown owner", "intMissing::intTotal(+1);")
    rejects("expired owner", "listIntA(1); listIntAEach(intI) {} intI::intN(+1);")
    rejects("escaped value", "listIntA(1); listIntAEach(intI) { intI::intN(+1); } printLine intN;")
    rejects("unchecked read", "listIntA(1); listIntAEach(intI) { if(intIOver(2)) { intI::intN(+1); } printLine intN; }")
    rejects("reserved parameter", "function f(intX, intY) { f::intY(+1); }")
    rejects("reserved item", "listIntA(1); listIntAEach(intI) { intI::intI(+1); }")
    rejects("cross function", "function f(intX, intY) {} function g(intX, intY) { f::intT(+1); }")
    pay = "function pay(intBalance, intAmount : > 0 <= intBalance ? 1 ?? 2, intOut : >= 0) { intOut = intBalance - intAmount; } "
    strict = "function take(intHave, intN : <= intHave, intOut) { intOut = intHave - intN; } "
    def examples(label, source, problem=None):
        try:
            for target in ("python", "csharp"):
                compile_source(source, target, d)
            check("example " + label, problem is None, "accepted")
        except LangError as e:
            check("example " + label, problem is not None and problem in str(e), e)
    examples("values and defaults", pay + "example pay(9, 4) = 5; example pay(9) = 7; example pay(9, 10) = 8; example pay(9, -4) = 8;")
    examples("contract rejects", strict + "example take(3, 4) fails;")
    examples("text, enum and return", 'enum size { Small, Big } function name(sizeA) { return 1; } '
             'function tag(sizeA, stringB ?? "x", stringOut) { if(sizeAEquals(size.Big)) { stringOut = "big" + stringB; } else { stringOut = ""; } } '
             'example tag(size.Big) = "bigx"; example tag(size.Small, "y") = ""; example name(size.Big) = 1;')
    examples("missing receiver", "function f(intA : > 0 ?? -1) { return this; } example f() = -1; example f(3) = 3;")
    items = ("model pet { stringName; int?Chip; listIntScores; } function twice(intN, intO) { intO = intN * 2; } listIntA(1, 2); listDoubleD(1.5); "
             'listStringS("a"); petA("x"); listPetAll(petA); printLine listIntA; printLine listDoubleD; printLine listStringS; printLine listPetAll; ')
    for label, source, problem in [
        ('Where without a test', 'printLine listIntAWhere();', 'Where takes a test'),
        ('Where without a place', 'listIntAWhere(Over(1));', 'where the answer goes'),
        ('Where set with =', 'listIntB = listIntAWhere(Over(1)); printLine listIntB;', 'put the name last'),
        ('Where with a number function', 'printLine listIntAWhere(Twice);', 'follow the answer with a test'),
        ('Where on the wrong type', 'printLine listStringSWhere(Over(1));', 'cannot compare'),
        ('Where with two bare tests', 'printLine listIntAWhere(Over(1) and Under(5));', 'start each with this'),
        ('Where with HasValue', 'printLine listIntAWhere(HasValue());', 'always has a value'),
        ('Where with an outer this', 'loop(1, 2) { printLine listIntAWhere(Over(this)); }', "'this' is unclear"),
        ('Where as a test', 'if(listIntAWhere(Over(1))) { printLine 1; }', 'Any, Every or Length'),
        ('Every on a number', 'intX = 5; printLine intXEvery(Over(1));', 'an int has no Every'),
        ('Equals on doubles in Any', 'printLine listDoubleDAny(Equals(1.5));', 'rarely exact'),
        ('dot through a list', 'printLine listPetAll.stringName;', 'listPetAllEach(this.stringName, ...)'),
        ('Each inside Each with a destination', 'listPetAllEach(this.listIntScoresEach(Twice, listIntB)); printLine listIntB;', 'join the lists'),
        ('Each inside Each with a block', 'listPetAllEach(this.listIntScoresEach() { printLine this; });', 'takes no block'),
        ('empty field for every item', 'listPetAllEach(this.int?Chip, listIntB); printLine listIntB;', 'this.int?Chip may be null'),
        ('Each with this and no place', 'listPetAllEach(this.stringName);', 'say where the answers go'),
        ('lists into a list of another type', 'listPetAllEach(this.listIntScores, listStringB); printLine listStringB;', 'expected a listString'),
        ('Each on a number answer', 'listIntASum()Each(printLine);', 'Each works on lists'),
        ('Each inside a line', 'printLine listIntAWhere(Over(1))Each(Twice, listIntB);', 'needs its own line'),
        ('function called where', 'function where(intA, intO) { intO = 1; }', 'already an action')
    ]:
        examples("items: " + label, items + source, problem)
    examples("fail line", 'function f(intA, intO) { if(intAOver(3)) { fail "too big"; } intO = 1; } example f(4) fails; example f(3) = 1;')
    examples("unexpected fail", 'function f(intA, intO) { fail "too big"; } example f(4) = 1;', "was rejected: too big")
    failing = ('function withdraw(intBalance, intAmount : > 0, intLeft) { if(intAmountOver(intBalance)) { fail "Not enough"; } intLeft = intBalance - intAmount; } '
               "function twice(intN, intOut) { intOut = intN * 2; } function safe(intN, intM : > 0 ? 1, intOut) { intOut = intN; } "
               "function calm(intN, intOut) { intOut = intNWithdraw(5)Or(0) + 1; } intW = 100; ")
    for label, source, problem in [
        ('fail and a value', 'function f(intA, intB : > 0 ? fail "x" < 9 ? 1, intO) { intO = 1; }', 'either fails or gets another value'),
        ('fail and one value for both', 'function f(intA, intB : > 0 ? fail "x" ??? 1, intO) { intO = 1; }', 'either fails or gets another value'),
        ('reason missing', 'function f(intA, intB : > 0 ? fail, intO) { intO = 1; }', 'say why'),
        ('reason is a number', 'function f(intA, intB : > 0 ? fail 5, intO) { intO = 1; }', 'say why'),
        ('fail without a requirement', 'function f(intA, intB ? fail "x", intO) { intO = 1; }', 'fail goes after a requirement'),
        ('fail when missing', 'function f(intA, intB : > 0 ?? fail "x", intO) { intO = 1; }', 'fail goes after a requirement'),
        ('new answer without a value', 'intWWithdraw(5, intL)Failed(stringWhy) { printLine stringWhy; } printLine intL;', 'intL has no value when this fails'),
        ('new answer set on one path', 'intWWithdraw(5, intL)Failed() { if(intWOver(3)) { intL = 1; } } printLine intL;', 'intL has no value when this fails'),
        ('new answer read too early', 'intWWithdraw(5, intL)Failed() { printLine intL; intL = 1; } printLine intL;', 'because the call failed'),
        ('empty block', 'intWWithdraw(5, intW)Failed(stringWhy) { }', 'would hide the failure'),
        ('no block', 'intWWithdraw(5, intW)Failed(stringWhy);', 'say what to do when it fails'),
        ('reason is not text', 'intWWithdraw(5, intW)Failed(intWhy) { printLine 1; }', 'name it like stringWhy'),
        ('reason after the block', 'intWWithdraw(5, intW)Failed(stringWhy) { printLine 1; } printLine stringWhy;', 'stringWhy does not exist here'),
        ('Failed on what never fails', 'intWTwice(intW)Failed() { printLine 1; }', 'leave out Failed'),
        ('Failed on a fallback', 'intWSafe(3, intW)Failed() { printLine 1; }', 'leave out Failed'),
        ('Failed on a handled failure', 'intWCalm(intW)Failed() { printLine 1; }', 'leave out Failed'),
        ('Failed on an action', 'listIntA(1); listIntAMax(intW)Failed() { printLine 1; }', 'leave out Failed'),
        ('Or on what never fails', 'printLine intWTwice()Or(0);', 'leave out Or'),
        ('Or on a calculation', 'printLine intW * 2 | Or(0);', 'leave out Or'),
        ('Or of another type', 'printLine intWWithdraw(5)Or("a");', 'expected an int, got a string'),
        ('Or without a place', 'intWWithdraw(5)Or(0);', 'as in Or(0, intLeft)'),
        ('Failed after print', 'printLine intWWithdraw(5)Failed() { printLine 1; }', 'a call on its own line'),
        ('Failed after Each', 'listIntA(1); listIntAEach(Withdraw(1), printLine)Failed() { printLine 1; }', 'a call on its own line'),
        ('Failed in a test', 'if(intWWithdraw(5)Failed()) { printLine 1; }', 'a call on its own line'),
        ('fail outside a function', 'fail "x";', 'only works inside a function'),
        ('fail without a reason', 'function f(intA, intO) { fail; }', 'say why'),
        ('fail with a number', 'function f(intA, intO) { fail 5; }', 'fail needs text'),
        ('code after fail', 'function f(intA, intO) { fail "x"; intO = 1; }', 'never runs'),
        ('fail on one path', 'function f(intA, intO) { if(intAOver(1)) { fail "x"; } }', 'not every path sets intO'),
        ('function called failed', 'function failed(intA, intO) { intO = 1; }', "cannot be called 'failed'"),
        ('type called fail', 'model fail { intA; }', 'one new lowercase word')
    ]:
        examples("failure: " + label, failing + source, problem)
    examples("wrong value", pay + "example pay(9, 4) = 6;", "pay(9, 4) gave 5, expected 6")
    examples("should fail", strict + "example take(3, 1) fails;", "gave 2, but should fail")
    examples("unexpected rejection", strict + "example take(3, 4) = 0;", "was rejected: intN <= intHave")
    examples("overflow is not a rejection", "function f(intA, intOut) { intOut = intA * intA; } example f(99999) fails;", "could not run: int overflow")
    examples("unknown function", "example nope(1) = 1;", "no function 'nope'")
    examples("value count", pay + "example pay(1, 2, 3) = 1;", "takes intBalance, intAmount")
    examples("value type", pay + 'example pay("a") = 1;', "is a int")
    examples("result type", pay + 'example pay(9) = "a";', "is a int")
    examples("needs literals", pay + "intA = 1; example pay(intA) = 1;", "not 'intA'")
    (d/"shop.nl").write_text(strict + "example take(3, 1) = 1;")
    examples("in an imported file", "using shop;", "shop.nl: line 1: example take(3, 1) gave 2")
    (d/"t.nl").write_text(strict + "\nexample take(3, 1) = 2;\n  example take(3, 1) = 1;")
    report = sh([sys.executable, str(here/"compiler.py"), "--check", str(d/"t.nl"), "--json"])
    issue = json.loads(report.stdout)["diagnostics"][0]
    check("example location", report.returncode == 1 and (issue["code"], issue["line"], issue["column"]) == ("NL105", 3, 3), issue)
    report = sh([sys.executable, str(here/"compiler.py"), "--examples", str(d/"t.nl")])
    check("example report", report.returncode == 1 and report.stdout.splitlines() == [
        "ok   take(3, 1) = 2", "FAIL line 3: take(3, 1) gave 2, expected 1", "2 examples, 1 failed"], report)
    def audits(label, source, problem=None):
        examples(label, source, problem)
        (d/"t.nl").write_text(source)
        x = sh([sys.executable, str(here/"namelang.py"), str(d/"t.nl")])
        check("interpreter " + label, bool(x.returncode) == (problem is not None) and (problem or "") in x.stderr, x)
    audits("misspelled assignment", "intTotal = 5; intTotl = 9; printLine intTotal;", "intTotl is set but never used; did you mean intTotal?")
    audits("unused list", "listIntA(1);", "listIntA is set but never used")
    audits("misspelled change", "intTotal = 5; intTotl(+9); printLine intTotal;", "intTotl is set but never used; did you mean intTotal?")
    audits("result from pieces", "function f(intX, stringOut) { stringOut(+intX, +intX); }")
    audits("only changed", "intA = 1; intA(+2);", "intA is set but never used")
    audits("unused in function", "function f(intX, intOut) { intOut = 1; intB = 2; }", "intB is set but never used")
    audits("unused owned value", "loop(1, 2, intRow) { intRow::intTotl(+1); }", "intTotl is set but never used")
    audits("used by a step", "intA = 1; intB = 2; intB(+intA); printLine intB;")
    audits("ignored answer and input", 'listIntA(1); listIntASum(intT); stringWaitRead("");')
    audits("empty function", "function f(intX, intOut) { }", "not every path sets intOut")
    audits("result on one path", "function f(intX, intOut) { if(thisOver(3)) { intOut = 1; } }", "not every path sets intOut")
    audits("result only in a loop", "function f(intX, intOut) { loop(1, intX) { intOut = this; } }", "not every path sets intOut")
    audits("return on one path", "function f(intX) { if(thisOver(3)) { return 1; } }", "not every path returns a value")
    audits("list never set", "function f(intX, listIntOut) { }", "listIntOut is never set")
    audits("list built in a loop", "function f(intX, listIntOut) { loop(1, intX) { listIntOutAdd(this); } }")
    audits("result on both paths", "function f(intX, intOut) { if(thisOver(3)) { return 1; } else { intOut = 2; } }")
    audits("result from a call", "function g(intX, intOut) { intOut = 1; } function f(intX, intOut) { intXG(intOut); }")
    audits("result in every enum case", "enum a { One, Two } function f(aX, intOut) { if(aXEquals(a.One)) { intOut = 1; } elseIf(aXEquals(a.Two)) { intOut = 2; } }")
    rejects("unknown bound", "function f(intA : > intB, intB) {}")
    rejects("no requirement", "function f(intA ? 2, intB) {}")
    rejects("bad default", 'function f(intA, intB ?? "x", intC) {}')
    rejects("missing input", "function f(intA, intB : > 0 ? 1, intC) {} intD; intDF(intE);")
    rejects("required after optional", "function f(intA, intB ?? 1, intC, intD) {}")
    rejects("unhandled null", "function f(intA, intB : > 0 ? 1, intC) {} intD; int?X; intDF(int?X,intE);")
    rejects("module that runs code", "using run;")
    for label, source, why in [         # what may be missing
        ('into a plain name', 'function maybe(intId, int?Out) { if(intIdOver(5)) { int?Out = intId; } } function pick(intId, int?Other, intOut) { return int?OtherOr(-9); } intA = 1; intAMaybe(intR); printLine intR;', 'name it int?R'),
        ('printed', 'function maybe(intId, int?Out) { if(intIdOver(5)) { int?Out = intId; } } function pick(intId, int?Other, intOut) { return int?OtherOr(-9); } intA = 1; printLine intAMaybe();', 'Maybe may give nothing'),
        ('in a calculation', 'function maybe(intId, int?Out) { if(intIdOver(5)) { int?Out = intId; } } function pick(intId, int?Other, intOut) { return int?OtherOr(-9); } intA = 1; printLine intAMaybe() + 1;', 'Maybe may give nothing'),
        ('tested', 'function maybe(intId, int?Out) { if(intIdOver(5)) { int?Out = intId; } } function pick(intId, int?Other, intOut) { return int?OtherOr(-9); } intA = 1; if(intAMaybe()Equals(3)) { printLine 1; }', 'Maybe may give nothing'),
        ('in a chain', 'function maybe(intId, int?Out) { if(intIdOver(5)) { int?Out = intId; } } function pick(intId, int?Other, intOut) { return int?OtherOr(-9); } intA = 1; printLine intAMaybe()Pick(3);', 'Maybe may give nothing'),
        ('in a list', 'function maybe(intId, int?Out) { if(intIdOver(5)) { int?Out = intId; } } function pick(intId, int?Other, intOut) { return int?OtherOr(-9); } intA = 1; listIntL(1); printLine intA; listIntLEach(Maybe, printLine);', 'Maybe may give nothing'),
        ('used unchecked', 'function maybe(intId, int?Out) { if(intIdOver(5)) { int?Out = intId; } } function pick(intId, int?Other, intOut) { return int?OtherOr(-9); } intA = 1; intAMaybe(int?R); printLine int?R;', 'null; check HasValue'),
        ('set again in a loop', 'function maybe(intId, int?Out) { if(intIdOver(5)) { int?Out = intId; } } function pick(intId, int?Other, intOut) { return int?OtherOr(-9); } intA = 1; int?N = 5; if(int?NHasValue()) { loop(1, 2) { intAMaybe(int?N); } printLine int?N; }', 'null; check HasValue'),
        ('null in a plain name', 'intA = 1; intA = null; printLine intA;', 'intA always has a value'),
        ('null in a list', 'listIntA(1); listIntA = null; printLine listIntA;', 'listIntA() to make it empty'),
        ('null printed', 'printLine null;', 'null only goes where'),
        ('null compared', 'intA = 1; if(intAEquals(null)) { printLine 1; }', 'use HasValue'),
        ('null in a value if', 'intA = 1; intX = if(intAOver(3), null)Else(4); printLine intX;', 'always gives a value'),
        ('null for what is needed', 'function f(intA, intB, intOut) { return intB; } intA = 1; printLine intAF(null);', 'always needs intB'),
        ('a ? and a default', 'function f(intA, int?B ?? 3, intOut) { return int?BOr(3); } printLine 1;', 'leave out the ?'),
        ('a requirement on what may be missing', 'function f(intA, int?B, intC : < int?B ?? 3, intOut) { return intC; } printLine 1;', 'may be missing'),
        ('an answer that is never set', 'function f(intA, int?Out) { if(intAOver(3)) { fail "x"; } } intA = 1; printLine intAF()Or(0);', 'int?Out is never set'),
        ('this for what may be missing', 'function f(int?A, intOut) { return this; } printLine 1;', 'may be missing'),
        ('the wrong type', 'function maybe(intId, int?Out) { if(intIdOver(5)) { int?Out = intId; } } function pick(intId, int?Other, intOut) { return int?OtherOr(-9); } intA = 1; string?S; printLine intAPick(string?S);', 'int?Other needs a'),
        ('an int for a double that may be missing', 'function g(intQ, double?D, doubleOut) { return double?DOr(1.5); } int?N; intA = 1; printLine intAG(int?N);', 'needs a double'),
        ('an interface', 'interface shape { function area(intOut); } function f(intA, shape?B, intOut) { return intA; } printLine 1;', 'an interface cannot be nullable'),
        ('a field with a model', 'model a { intX; } model b { a?Y; } printLine 1;', 'a field cannot hold a model'),
        ('a list', 'function f(intA, listInt?B, intOut) { return intA; } printLine 1;', 'cannot be nullable'),
        ('an example', 'function maybe(intId, int?Out) { if(intIdOver(5)) { int?Out = intId; } } function pick(intId, int?Other, intOut) { return int?OtherOr(-9); } intA = 1; example maybe(3) = 4; printLine intA;', 'gave null, expected 4'),
        ('one that may be either', 'function maybe(intId, int?Out) { if(intIdOver(5)) { int?Out = intId; } } function pick(intId, int?Other, intOut) { return int?OtherOr(-9); } intA = 1; intAPick(intA)Pick(3, intC); printLine intC;', 'with null for one that is missing'),
        ('a missing one in front', 'function f(intA, int?B, intC, intOut) { return intC; } intA = 1; printLine intAF();', 'takes 2 values'),
    ]:
        (d/"t.nl").write_text(source, encoding="utf-8")
        for engine in ("run", "python", "csharp"):
            try:
                x = sh([sys.executable, str(here/"namelang.py"), str(d/"t.nl")]).stderr if engine == "run" else compile_source(source, engine, d)
            except LangError as e:
                x = str(e)
            check(f"rejects a missing value: {label} ({engine})", why in x, x)
    rejects("unknown library", "using nothing_here;")
    rejects("name clash", "function twice(intA, intB) { } using m;")
    rejects("library in a function", "using math; function f(intA, intB) { intB = math.factorial(intA); }")
    rejects("library for C#", "using math;", "csharp")
    x = sh([sys.executable, str(here/"namelang.py"), str(here/"tests/dotnet.nl")])      # paths start at the folder it runs in
    check(".NET by its own names", x.stdout == (here/"tests/dotnet.txt").read_text() and not x.returncode, x)
    (d/"t.nl").write_text('target csharp;\nusing System.IO;\n\nprintLine "first";\nif(File.Exists("no")Equals(false)) {\n    stringA = File.ReadAllText("no/file");\n    printLine stringA;\n}')
    x = sh([sys.executable, str(here/"namelang.py"), str(d/"t.nl")])
    check(".NET failure tells the line", x.stdout == "first\n" and x.stderr.startswith("error: line 6: Could not find") and x.returncode == 1, x)
    code = compile_source((d/"t.nl").read_text(), "csharp", d)
    check(".NET names stay as they are", 'stringA = File.ReadAllText("no/file");' in code and "using System.IO;" in code and "#line" not in code, code)
    both("a library that fails", """using json;
pyData = json.loads("{bad")Failed(stringWhy) { pyData = json.loads("[1]"); } printLine pyData;
intA = json.loads("x")Or(3); printLine intA; intA = json.loads("4")Or(3); printLine intA; intA = json.loads("4.5")Or(5); printLine intA;
json.loads("x")Failed() { printLine "no"; }""", "[1]\n3\n4\n5\nno\n")
    rejects("library value unset when it fails", 'using json; pyData = json.loads("{")Failed() { printLine 1; } printLine pyData;')
    both("one item", 'model pet { stringName; intAge = 1; } petRex("Rex"); listPetAll(petRex); listPetAllAt(0, petOne); petOne.intAge(+4); printLine petOne.intAge; '
         'printLine listPetAll; listIntA(5, 6); printLine listIntAAt(end) - listIntAAt(0); stringA = ""; printLine stringASplit(newLine);',
         "5\n[Pet(Name=Rex, Age=1)]\n1\n[]\n")
    for label, source in [("past the end", "listIntA(1); printLine listIntAAt(1);"), ("below 0", "listIntA(1); intB = 0; printLine listIntAAt(intB - 1);"),
                          ("last of none", "listIntA(); printLine listIntAAt(end);")]:
        (d/"t.nl").write_text(source)
        x = sh([sys.executable, str(here/"namelang.py"), str(d/"t.nl")])
        (d/"t.py").write_text(compile_source(source, "python", d))
        y = sh([sys.executable, str(d/"t.py")])
        check("no item " + label, "there is no item" in x.stderr and "there is no item" in y.stderr and x.returncode and y.returncode, (x, y))
    for label, line in [("split without a separator", "stringASplit(listStringB);"), ("split on nothing", 'stringASplit("", listStringB);'),
                        ("split on a number", "stringASplit(5, listStringB);"), ("split without a place", 'stringASplit(" ");'),
                        ("split into text", 'stringASplit(" ", stringB);'), ("this in the middle", 'stringASplit(" ", this)Length(intB);'),
                        ("this after a named answer", 'stringASplit(" ", listStringB)Split(, this);'), ("newLine as a value", "stringB = newLine;"),
                        ("a named answer inside a line", 'printLine stringASplit(" ", listStringB)Length();')]:
        rejects(label, 'stringA = "a b"; ' + line + (" printLine listStringB;" if "listStringB" in line else ""))
    for label, line in [("a key without a value", 'mapIntA("x");'), ("a key that is a number", "mapIntA(1, 2);"), ("text in a map of ints", 'mapIntA("x", "y");'),
                        ("a double in a map of ints", 'mapIntA("x", 1.5);'), ("one name for a pair", "mapIntAEach(stringK) { printLine stringK; }"),
                        ("an action on each pair", "mapIntAEach(printLine);"), ("a number as key in each", "mapIntAEach(intK, intV) { printLine intK + intV; }"),
                        ("the wrong value in each", "mapIntAEach(stringK, stringV) { printLine stringK + stringV; }"), ("add to a map", 'mapIntAAdd("x", 1);'),
                        ("compare maps", 'if(mapIntAEquals(mapIntA)) { printLine 1; }'), ("a value without At", 'printLine mapIntA("a");'),
                        ("a place in a map", "printLine mapIntAAt(0);"), ("the end of a map", "printLine mapIntAAt(end);"), ("a map action on a list", 'listIntB(1); printLine listIntBHas("x");'),
                        ("remove as a value", 'printLine mapIntARemove("a");'), ("a map that may be empty", 'mapInt?B("x", 1); printLine mapInt?B;'),
                        ("dict", 'dictIntB("x", 1); printLine dictIntB;'), ("a map made in a loop", "loop(1, 2, intB) { mapIntC(\"x\", intB); } printLine mapIntC;")]:
        rejects(label, 'mapIntA("a", 1); printLine mapIntA; ' + line)
    rejects("a list with brackets as a value", "listIntA(1); printLine listIntA(0);")
    both("a length of 1 is not true", 'stringA = "a"; if(stringALength()Equals(1)) { printLine "one"; } printLine if(stringATrim()Length()Equals(0), "none")Else("some");', "one\nsome\n")
    both("a new value and its copy", "model pet { stringName; listIntToys; } function make(stringName, petOut) { petOut(stringName); petOut.listIntToysAdd(1); } "
         'stringA = "Rex"; stringAMake(petA); petB = petA; petB.listIntToysAdd(2); listPetAll(petA, petB); petA.listIntToysAdd(3); stringAMake(petA); printLine listPetAll; printLine petA;',
         "[Pet(Name=Rex, Toys=[1]), Pet(Name=Rex, Toys=[1, 2])]\nPet(Name=Rex, Toys=[1])\n")
    from namelang import run as interpret
    tool = 'model tool { stringName; intFlutes : > 0 ? fail "No flutes"; } '
    for label, source, why in [
        ("a default that breaks its rule", "model tool { intFlutes = 0 : > 0; }", "breaks its own rule"),
        ("an empty field's default that breaks its rule", "model tool { int?Life = 0 : > 0; }", "breaks its own rule"),
        ("a rule before the default", "model tool { intFlutes : > 0 = 1; }", "put the default first"),
        ("another value for a bad field", "model tool { intFlutes : > 0 ? 1; }", "always fails"),
        ("a value for a missing field", "model tool { intFlutes : > 0 ?? 1; }", "always fails"),
        ("a rule on text", "model tool { stringName : > 0; }", "compares a number"),
        ("a rule with another field", "model tool { intLow; intHigh : > intLow; }", "not with intLow"),
        ("a rule without :", "model tool { intLow > 0; }", "put ':' before"),
        ("a rule with an exact double", "model tool { doubleLow : == 0; }", "rarely exact"),
        ("an empty model that breaks its rule", tool + "toolA; printLine toolA;", "cannot start empty"),
        ("an empty global that breaks its rule", tool + "globalToolA; printLine globalToolA;", "cannot start empty"),
        ("an empty model inside a model", tool + "model box { toolMain; } boxA; printLine boxA;", "because toolMain.intFlutes > 0"),
        ("a result with only a field", tool + "function make(intN, toolOut) { toolOut.intFlutes = intN; }", "not every path sets toolOut"),
        ("a result set on one path", tool + 'function make(intN, toolOut) { if(intNOver(3)) { toolOut("a", intN); } }', "not every path sets toolOut"),
        ("a field before the values", tool + 'function make(intN, toolOut) { toolOut.intFlutes = 3; toolOut("a", intN); }', "no value yet"),
        ("Failed on a model without rules", 'model pet { stringName; } petA("x")Failed() { petA("y"); } printLine petA;', "nothing on this line can fail"),
        ("Failed on a field without a rule", tool + 'toolA("a", 1); toolA.stringName = "b" Failed() { printLine 1; } printLine toolA;', "nothing on this line can fail"),
        ("Failed on a number of its own", "intA = 1; intA(+1)Failed() { printLine 1; } printLine intA;", "nothing on this line can fail"),
        ("a new model without values when it fails", tool + 'toolA("a", 0)Failed(stringWhy) { printLine stringWhy; } printLine toolA;', "has no value when this fails"),
    ]:
        for engine, start in (("compiler", lambda text: compile_source(text, "python", d)), ("interpreter", interpret)):
            try:
                start(source)
                check(f"rejects {label} in the {engine}", False)
            except LangError as e:
                check(f"rejects {label} in the {engine}", why in str(e), e)
    code = compile_source(tool + "function make(intN, toolOut) { toolOut(\"a\", intN); }", "csharp", d, library=True)
    check("a field's rule is in the C# property", 'set { if (value <= 0) throw new Failure("No flutes"); _Flutes = value; }' in code, code)
    for label, line, why in [("a text action on a number", "intB = 5; printLine intBTrim();", "an int has no Trim"), ("another word for Has", 'printLine stringAContains("a");', "write Has"),
                             ("text without a place", "stringATrim();", "where the answer goes"), ("looking for a number", "printLine stringAStartsWith(5);", "expected a string"),
                             ("Or after Trim", 'printLine stringATrim()Or("");', "always gives a value"), ("a value for Trim", 'printLine stringATrim("a");', "no values"),
                             ("Before without a text", "printLine stringABefore();", "1 value"), ("a function called trim", "", "already an action"),
                             ("Not on a bool", "boolB = true; if(boolBNot(true)) { printLine 1; }", "write boolBEquals(false)"), ("Not(false) on a bool", "boolB = true; if(boolBNot(false)) { printLine 1; }", "write boolB"),
                             ("Not on a bool answer", 'if(stringAHas("a")Not(true)) { printLine 1; }', "write Equals(false)"), ("Not on a double", "doubleB = 1; if(doubleBNot(1)) { printLine 1; }", "rarely exact"),
                             ("Not with another type", "intB = 1; if(intBNot(stringA)) { printLine 1; }", "cannot compare"), ("Not twice", 'if(stringANot("b")) { printLine 1; } elseIf(stringANot("b")) { printLine 2; }', "never reached"),
                             ("Round to no decimals", "doubleB = 1; printLine doubleBRound(0);", "from 1 to 10"), ("Round to a variable", "doubleB = 1; intC = 2; printLine doubleBRound(intC);", "from 1 to 10"),
                             ("Round(2) into an int", "doubleB = 1; doubleBRound(2, intC); printLine intC;", "cannot hold a fraction"), ("Round(2) without a place", "doubleB = 1; doubleBRound(2);", "end Round(2, ...)")]:
        source = ("function trim(stringA, stringB) { stringB = stringA; } " if not line else "") + 'stringA = "a"; printLine stringA; ' + line
        try:
            compile_source(source, "python", d)
            check("rejects " + label, False)
        except LangError as e:
            check("rejects " + label, why in str(e), e)
    for label, line in [("no key", 'printLine mapIntAAt("b");'), ("no key in a function", 'printLine mapIntAFind("b");')]:
        source = 'function find(mapIntAll, stringKey, intOut) { mapIntAllAt(stringKey, intOut); } mapIntA("a", 1); ' + line
        (d/"t.nl").write_text(source)
        x = sh([sys.executable, str(here/"namelang.py"), str(d/"t.nl")])
        (d/"t.py").write_text(compile_source(source, "python", d))
        y = sh([sys.executable, str(d/"t.py")])
        check(label + " in the map", all('there is no "b" in the map' in r.stderr and r.returncode for r in (x, y)), (x, y))
    rejects("an input or the answer", 'function f(stringT, stringM ?? "!", stringO) { stringO = stringT + stringM; } '
            'stringA = "a"; stringB = "b"; stringAF(stringB)F("?", stringC); printLine stringB + stringC;')
    rejects("single quotes without a double one", "printLine 'a';")
    rejects("an enum that may be empty", "enum size { Small } size?A; printLine size?A;")
    rejects("JSON into a number", 'stringA = "1"; stringAFromJson(intB); printLine intB;')
    rejects("JSON for two fields with one name", 'model pet { intAge; stringAge; } stringA = "{}"; stringAFromJson(petB); printLine petB;')
    rejects("JSON for a model inside a model", 'model pet { intAge; stringAge; } model home { listPetAll; } stringA = "{}"; stringAFromJson(homeB); printLine homeB;')
    for label, source in {
        "JSON of a number": "intA = 1; printLine intAToJson();",
        "JSON of text": 'stringA = "1"; printLine stringAToJson();',
        "JSON of an enum": "enum size { Small } sizeA = size.Small; printLine sizeAToJson();",
        "JSON of two fields with one name": 'model pet { intAge; stringAge; } petA(1, "x"); printLine petAToJson();',
        "JSON of a list of them": 'model pet { intAge; stringAge; } petA(1, "x"); listPetAll(petA); printLine listPetAllToJson();',
        "JSON of an interface": "interface bag { function size(intOut); } function f(intA, bagB, stringOut) { bagB.size(intC); bagBToJson(stringOut); }",
        "JSON with a value": "listIntA(1); printLine listIntAToJson(2);",
        "JSON that goes nowhere": "listIntA(1); listIntAToJson();",
        "JSON in an int": "listIntA(1); listIntAToJson(intB); printLine intB;",
    }.items():
        rejects(label, source)
    rejects("JSON as a value", 'model pet { intAge; } stringA = "{}"; printLine stringAFromJson();')
    rejects("a model without a value when JSON is wrong", 'model pet { intAge; } stringA = "{}"; stringAFromJson(petB)Failed(stringWhy) { printLine stringWhy; } printLine petB;')
    rejects("text as a place", 'listIntA(1); printLine listIntAAt("a");')
    try:
        compile_source("function gone(intA, intB) { intB = intA; } listIntA(1); listIntAAt(0, intIfGone);", "python", d)
        check("a name that ends in a function", False)
    except LangError as e:
        check("a name that ends in a function", "Gone is a function; give the answer another name" in str(e), e)
    (d/"mine.py").write_text("def double(n):\n    return n * 2\n")
    both("your own Python", "using mine; intA = mine.double(4); printLine intA;", "8\n")

    code = compile_source("enum size { Small } model pet { size?Coat; listStringToys; } "
                          "function readPet(stringRaw, petOut) { stringRawFromJson(petOut); }", "csharp", d, library=True)
    check("JSON in a library", "JsonReader.Pet(" in code and "Rt.JsonEnum<Size>" in code and "class Failure" in code, code)

    code = compile_source("model pet { stringName; } function send(listPetAll, stringOut) { listPetAllToJson(stringOut); }", "csharp", d, library=True)
    check("writing JSON in a library", "JsonWriter.Pet" in code and "using System.Linq;" in code and "JsonReader" not in code, code)

    # A database: the same answers from the interpreter and from Python with its .sql file.
    from compiler import main as compile_file
    program = (here/"tests/database.nl").read_text(encoding="utf-8")
    (d/"stock.nl").write_text(program, encoding="utf-8")
    want = (here/"tests/database.txt").read_text(encoding="utf-8")
    x = sh([sys.executable, str(here/"namelang.py"), str(d/"stock.nl")])
    compile_file(d/"stock.nl")
    y = sh([sys.executable, str(d/"stock_out.py")])
    check("a database", x.stdout == want == y.stdout, (x, y))
    code = (d/"stock_out.py").read_text(encoding="utf-8")
    check("SQL goes in its own file", "INSERT" not in code and "-- function count(intCount)\nSELECT COUNT(*) FROM tools;" in (d/"shop.sql").read_text(encoding="utf-8"), code)
    compile_file(d/"stock.nl")          # its own file may be written again
    (d/"shop.sql").write_text("mine")
    try:
        compile_file(d/"stock.nl")
        check("someone else's .sql file is kept", False)
    except LangError as e:
        check("someone else's .sql file is kept", "is already there" in str(e) and (d/"shop.sql").read_text() == "mine", e)
    tables = "// it's the tables\nCREATE TABLE IF NOT EXISTS tools (id INTEGER, name TEXT);\n"
    def question(sql, after="", head="f(stringName, listToolAll)", tables=tables, more_head=""):
        head = head.replace("stringName", more_head or "stringName")
        return f"model tool {{ intId; stringName; }}\ndatabase shop {{\n{tables}function {head} {{\n{sql}\n}}\n}}\n{after}"
    good = "SELECT id, name FROM tools WHERE name = :stringName;"
    compile_source(question(good), "python", d)
    for label, source, why in [
        ("a wrong column", question("SELECT id, nme FROM tools WHERE name = :stringName;"), "line 6: no such column: nme"),
        ("a missing column", question("SELECT id FROM tools WHERE name = :stringName;"), "has no name column"),
        ("a column too many", question("SELECT id, name, 1 AS extra FROM tools WHERE name = :stringName;"), 'no "extra" in tool'),
        ("an unknown input", question("SELECT id, name\nFROM tools WHERE name = :stringNam;"), "line 7: :stringNam is not an input"),
        ("an input that is not used", question("SELECT id, name FROM tools;"), "does not use stringName"),
        ("a list from a change", question("DELETE FROM tools WHERE name = :stringName;"), "end it with an int"),
        ("two columns for one value", question(good, head="f(stringName, listIntAll)"), "this gives 2: id, name"),
        ("two statements", question(good + " SELECT 2;"), "one statement"),
        ("no SQL", question("// nothing"), "has no SQL"),
        ("a whole model as input", question("SELECT id, name FROM tools WHERE name = :toolOne;", head="f(toolOne, listToolAll)"), "say which field"),
        ("an unknown field", question("SELECT id, name FROM tools WHERE name = :toolOne.stringNme;", head="f(toolOne, listToolAll)"), "no field"),
        ("a table made twice", question(good, tables="CREATE TABLE tools (id INTEGER, name TEXT);\n"), "write IF NOT EXISTS"),
        ("a table without ;", question(good, tables="CREATE TABLE IF NOT EXISTS\ntools (id INTEGER, name TEXT)\n"), "line 3: end this SQL with ;"),
        ("tables that are not SQL", question(good, tables="CREATE TABL x (id INTEGER);"), "syntax error"),
        ("a database without a file", question(good, "shopA; printLine shopA;"), "it needs a file"),
        ("a function called close", question(good, head="close(stringName, listToolAll)"), "its own close"),
        ("a default in a database", question(good, head='f(stringName ?? "x", listToolAll)'), "check the values before"),
        ("Together on a number", question(good, "intA = 1; intATogether { printLine 1; }"), "for a database"),
        ("Together with nothing in it", question(good, 'shopA("x"); shopATogether { }'), "in the block"),
        ("tables after a function", question(good).replace("}\n}\n", "}\nCREATE TABLE IF NOT EXISTS x (a);\n}\n"), "above the first function"),
        ("a database that is not closed", question(good).rstrip("\n}"), "expected '}'"),
    ]:
        try:
            compile_source(source, "python", d)
            check("rejects " + label, False)
        except LangError as e:
            check("rejects " + label, why in str(e), e)
    rejects("a database in C#", question(good), "csharp")
    program = (here/"tests/methods.nl").read_text(encoding="utf-8")
    (d/"methods.nl").write_text(program, encoding="utf-8")
    (d/"shop.sql").unlink()
    x = sh([sys.executable, str(here/"namelang.py"), str(d/"methods.nl")])
    compile_file(d/"methods.nl")
    y = sh([sys.executable, str(d/"methods_out.py")])
    check("statements and SQL in one function", x.stdout == (here/"tests/methods.txt").read_text(encoding="utf-8") == y.stdout, (x, y))
    check("SQL between statements has its own name", "-- function add(stringName, double?Size)\n" in (d/"shop.sql").read_text(encoding="utf-8")
          and "-- function add_2()\n" in (d/"shop.sql").read_text(encoding="utf-8"))
    NONE = "function check(intOne, null) { if(intOneOver(5)) { fail \"big\"; } }\nintA = 1;\n"
    program = (here/"tests/rows.nl").read_text(encoding="utf-8")
    (d/"rows.nl").write_text(program, encoding="utf-8")
    (d/"shop.sql").unlink()
    x = sh([sys.executable, str(here/"namelang.py"), str(d/"rows.nl")])
    compile_file(d/"rows.nl")
    y = sh([sys.executable, str(d/"rows_out.py")])
    check("rows with fields from the SQL", x.stdout == (here/"tests/rows.txt").read_text(encoding="utf-8") == y.stdout, (x, y))
    check("a typed name in the SQL file", 'MAX(minutes) AS "double?Longest"' in (d/"shop.sql").read_text(encoding="utf-8"))
    from core.rows import pieces, Reader
    import sqlite3
    link = sqlite3.connect(":memory:")
    link.executescript('''CREATE TABLE a (id INTEGER PRIMARY KEY, name TEXT NOT NULL, size REAL, kind KIND NOT NULL, raw BLOB);
        CREATE TABLE b (a_id INT NOT NULL, note VARCHAR(9), "end" INT);
        CREATE VIEW c AS SELECT a.id, a.name, (SELECT MAX(size) FROM a) AS "double?Top" FROM a;
        CREATE VIEW d(x, y) AS SELECT id, size FROM a;''')
    reader = Reader(link, ["kind"])
    for sql, wanted in {
        "SELECT * FROM a": "id:int name:string size:double? kind:kind raw:?",
        "SELECT DISTINCT a.id, x.note n FROM a AS q, b x JOIN a ON a.id = x.a_id": "id:int n:string?",
        "SELECT a.name, b.a_id FROM a LEFT JOIN b ON b.a_id = a.id": "name:string a_id:int?",
        "SELECT a.name, b.a_id FROM a RIGHT JOIN b ON b.a_id = a.id": "name:string? a_id:int",
        "SELECT * FROM c": "id:int name:string double?Top:double?",
        "SELECT x, y FROM d WHERE x IN (SELECT id FROM a)": "x:int y:double?",
        "SELECT * FROM (SELECT id, name FROM a) JOIN (SELECT id, size FROM a) USING (id)": "id:int name:string size:double?",
        "WITH m AS (SELECT AVG(size) AS doubleMean, kind FROM a GROUP BY 2) SELECT m.*, 1 AS intOne FROM m": "doubleMean:double kind:kind intOne:int",
        "WITH m(p) AS (SELECT id FROM a) SELECT p FROM m": "p:int",
        "SELECT id FROM a UNION SELECT note FROM b": "id:?", "SELECT name FROM a UNION ALL SELECT note FROM b": "name:string?",
        "INSERT INTO a (name) VALUES (:x) RETURNING id, name": "id:int name:string", "DELETE FROM b RETURNING *": 'a_id:int note:string? end:int?',
        "UPDATE a SET size = 1 RETURNING size": "size:double?",
        "SELECT CASE WHEN id > 1 THEN 'x, FROM' ELSE name END AS stringWhat, COUNT(*) FROM a -- , more\n": "stringWhat:string :?",
        "SELECT value, a.id FROM a, json_each(a.name)": "value:? id:int", "SELECT id + 1 FROM a": ":?", 'SELECT b."end" FROM b': "end:int?",
    }.items():
        found = " ".join(f"{c.name}:{c.type}{'?' * c.empty}" for c in reader.query(pieces(sql), {}))
        check("columns of " + sql, found == wanted, found)
    def inside(body, after="", head="f(stringName, listToolAll)", more=""):
        return question(good, after, head="g(stringName, listToolAll)").replace("\n}\n}\n", f"\n}}\n{more}function {head} {{\n{body}\n}}\n}}\n")
    ask = "self.sql(listToolAll) { SELECT * FROM tools WHERE name = :stringName; }"
    compile_source(inside(ask), "python", d)
    for label, source, why in [
        ("a name SQL cannot see", inside("self.sql(listToolAll) { SELECT * FROM tools WHERE name = :stringOther; }"), "stringOther does not exist here"),
        ("a wrong column between statements", inside("intA = 1;\nself.sql(listToolAll) {\n SELECT nme FROM tools WHERE id = :intA; }"), "line 11: no such column: nme"),
        ("rows that go nowhere", inside(ask + " self.sql() { SELECT 1; }"), "say where they go"),
        ("a change into a list", inside("self.sql(listToolAll) { DELETE FROM tools; }"), "end it with an int"),
        ("self.sql in a model", "model pet { stringName; function f(intOut) { self.sql(intOut) { } } }", "for the functions of a database"),
        ("a function called sql", inside(ask, head="sql(stringName, listToolAll)"), "its own sql"),
        ("a private function of a database", inside("self.g(stringName, listToolAll);", 'shopA("x"); printLine shopA.h("a");', more="private function h(stringName, intA) { stringNameLength(intA); }\n"),
         "h is private, so only the functions of shop can use it"),
        ("a private function of a model", "model pet { stringName; private function f(intOut) { intOut = 1; } }\npetA(\"x\"); printLine petA.f();", "f is private"),
        ("a private function in a chain", "model pet { stringName; private function f(petOut) { petOut = self; } function g(petOut) { petOut = self; } }\npetA(\"x\"); printLine petA.g().f();", "f is private"),
        ("a private function in Each", "model pet { stringName; private function f(intOut) { intOut = 1; } }\nlistPetA(); listPetAEach(f, printLine);", "f is private"),
        ("an answer that isn't there", NONE + "intB = intACheck();", "put the name last"),
        ("Or on nothing", NONE + "printLine intACheck()Or(1);", "gives nothing back"),
        ("a test of nothing", NONE + "if(intACheck()Over(1)) { printLine 1; }", "gives nothing back"),
        ("a place for nothing", NONE + "intACheck(intB); printLine intB;", "takes 0 values; it gives nothing back"),
        ("a call after nothing", NONE + "intACheck()Abs(intB); printLine intB;", "gives nothing back"),
        ("nothing in a calculation", NONE + "printLine intACheck() + 1;", "gives nothing back"),
        ("nothing in a list", NONE + "listIntA(1); listIntAEach(Check, printLine);", "expected ')'"),
        ("an example of nothing", NONE + "example check(1) = 2;", "can only say it fails"),
        ("an example that works", NONE + "example check(1) fails;", "worked, but should fail"),
        ("an interface with an answer for null", "interface shape { function f(null); }\nmodel pet implements shape { stringName; function f(intOut) { intOut = 1; } }", "matching parameter types"),
        ("a type called null", "model null { intA; }", "a type name must be"),
        ("a change that is lost beside a check", "model pet { intA; function f(null) { self.intA(+1); if(self.intAOver(5)) { fail \"x\"; } } }", "self is a copy"),
        ("rows for null", question(good, head="g(stringName, null)"), "end it with where they go"),
        ("a count without a type", inside("self.sql(rowA) { SELECT COUNT(*) FROM tools; }\nlistToolAll();"), "say what type COUNT(*) is, as in COUNT(*) AS intTotal"),
        ("a row's missing field", inside("self.sql(rowA) { SELECT id FROM tools; }\nif(rowA.stringNameEquals(\"x\")) { listToolAll(); } listToolAll();"), "row has no field"),
        ("a row as an input", question(good, more_head="rowOne"), "a plain row stays inside its function"),
        ("a row outside a database", "rowOne = 1;", "a plain row is only for what self.sql gives"),
        ("a type called row", question(good, "model row { intA; }"), "row is the word for what SQL gives"),
        ("a row from nowhere", inside("listToolAll(); rowB = 1;"), "rowB is not a row yet"),
        ("one name for two rows", inside("self.sql(rowA) { SELECT id AS intId FROM tools; }\nself.sql(rowA) { SELECT name AS stringName FROM tools; }\nlistToolAll();"), "rowA already holds intId, and here it would hold stringName"),
        ("a column twice", inside("self.sql(rowA) { SELECT id, id FROM tools; }\nlistToolAll();"), "two columns are called Id"),
        ("a wrong column in a row", inside("self.sql(rowA) { SELECT nope FROM tools; }\nlistToolAll();"), "no such column: nope"),
        ("an unchecked row", inside("self.sql(row?A) { SELECT id AS intId FROM tools; }\nif(row?A.intIdOver(1)) { listToolAll(); } listToolAll();"), "check row?AHasValue() before using"),
        ("a list with a ?", inside("self.sql(listTool?A) { SELECT * FROM tools; }\nlistToolAll();"), "cannot be nullable"),
        ("a change into a row", inside("self.sql(rowA) { DELETE FROM tools; }\nlistToolAll();"), "gives no rows for rowA"),
        ("a typed name for another type", question("SELECT id, name AS intName FROM tools WHERE name = :stringName;"), "intName cannot go into stringName of tool"),
        ("a misspelled type", inside("self.sql(strngA) { SELECT name FROM tools LIMIT 1; }\nlistToolAll();"), "did you mean stringA?"),
        ("a nullable database", question(good, "shop?A; printLine 1;"), "a database cannot be nullable"),
        ("public", "public function f(intA, intB) { intB = intA; }", "leave out public"),
        ("protected", "model pet { stringName; protected function f(intOut) { intOut = 1; } }", "write private"),
        ("a private field", "model pet { private stringName; }", "only a function can be private"),
        ("a private function an interface needs", "interface shape { function f(intOut); }\nmodel pet implements shape { stringName; private function f(intOut) { intOut = 1; } }", "cannot be private"),
    ]:
        try:
            compile_source(source, "python", d)
            check("rejects " + label, False)
        except LangError as e:
            check("rejects " + label, why in str(e), e)
    (d/"helped.nl").write_text("private function half(intA, intB) { intB = intA / 2 | Floor; }\nfunction quarter(intA, intB) { intAHalf()Half(intB); }")
    for line, why in [("using helped;\nintA = 8;\nprintLine intAHalf();", "half is private to helped.nl"), ("from helped using half;", "half is private to helped.nl")]:
        try:
            compile_source(line, "python", d)
            check("rejects " + line, False)
        except LangError as e:
            check("rejects " + line, why in str(e), e)
    for target in ("python", "csharp"):
        compile_source("using helped;\nintA = 8;\nprintLine intAQuarter();", target, d)
    code = compile_source("private function half(intA, intB) { intB = intA; }\nfunction f(intA, intB) { intAHalf(intB); }\n"
                          "model pet { stringName; private function g(intOut) { intOut = 1; } function h(intOut) { self.g(intOut); } }", "csharp", d, library=True)
    check("private in a C# library", "internal static int fn_Half(" in code and "public static int fn_F(" in code
          and "internal static int fn_pet_G(" in code and "public int H()" in code and "public int G()" not in code, code)

    # A folder with a project.nl becomes a Python project.
    import project
    shop = d/"shop"
    (shop/"core").mkdir(parents=True)
    (shop/"project.nl").write_text("target python;")
    (shop/"core/__init__.py").write_text("")
    (shop/"core/priceList.nl").write_text("""enum status { Open, NotPaid }
model order { int?OldPrice; int?NewPrice; statusNow = status.NotPaid; stringText; function label(stringOut) { stringOut = "M_status.Open " + self.stringText; } }
function withDiscount(intPrice : > 0 ? fail "No price", intOff ?? 10, intOut) { intOut = intPrice - intOff; }
function addOne(listIntAll, listIntOut) { listIntAllAdd(1); listIntOut = listIntAll; }
function rename(orderOne, orderOut) { orderOne.stringText = "new"; orderOut = orderOne; }
function text(intA, intB) { intB = intA; }
model tool { intFluteCount : > 0 ? fail "No flutes"; int?Life = 9 : > 5; function dull(toolOut) { toolOut = self; toolOut.intFluteCount(-1); } }
function readTool(stringRaw, toolOut) { stringRawFromJson(toolOut); }
private function hiddenOne(intA, intB) { intB = intA; }
function seen(intA, intB) { intAHiddenOne(intB); }""")
    (shop/"core/stock.nl").write_text("""model page { stringName; listStringTags; }
database shelf {
    CREATE TABLE IF NOT EXISTS pages (name TEXT, tags TEXT);
    function add(pageNew, intChanged) { INSERT INTO pages VALUES (:pageNew.stringName, :pageNew.listStringTags); }
    function all(listPageAll) { SELECT * FROM pages; }
    function rename(stringName, intChanged) { UPDATE pages SET name = :stringName; }
    private function count(intOut) { SELECT COUNT(*) FROM pages; }
    function twice(stringName, intOut) {
        selfTogether { self.sql() { INSERT INTO pages VALUES (:stringName, '[]'); } self.count(intOut); intOut(*2); }
    }
}
function renameAll(shelfMain, stringName, intChanged) { shelfMainTogether { shelfMain.rename(stringName, intChanged); } }""")
    (shop/"app.py").write_text("""from core.price_list import Order, Status, Tool, add_one, read_tool, rename, text_, with_discount
mine, order = [5], Order(text="a")
print(with_discount(30), with_discount(30, 5), with_discount(intPrice=9, intOff=1), add_one(mine), mine)
print(rename(order).text, order.text, order.label(), order.now is Status.NOT_PAID, Status.NOT_PAID.value, order.old_price, text_(3))
try: with_discount(0)
except ValueError as e: print(e)
tool = read_tool('{"flute_count": 1}')
def change(): tool.life = 5
for wrong in (Tool, lambda: Tool(0), tool.dull, change, lambda: read_tool('{"flute_count": 0}')):
    try: wrong(); print("no")
    except ValueError as e: print(e)
print(tool)
from core.stock import Page, Shelf, rename_all
shelf = Shelf("new folder/pages.db")
print(shelf.add(Page("b", ["x"])), shelf.all(), rename_all(shelf, "z"), shelf.all()[0].name)
try:
    with shelf.together():
        shelf.add(Page("c"))
        raise KeyError("stop")
except KeyError: print(len(shelf.all()))
shelf.close()
open("used.db", "a").write("x")
""")
    (shop/"used.db").write_text("empty")
    out, kept = project.build(shop)
    x = subprocess.run([sys.executable, "app.py"], cwd=out, capture_output=True, text=True)
    check("a project runs", x.stdout == "20 25 8 [5, 1] [5]\nnew a M_status.Open a True NotPaid None 3\nNo price\nNo flutes\nNo flutes\nNo flutes\ncontract failed: int?Life > 5\n\"flute_count\": No flutes\n"
          "Tool(FluteCount=1, Life=9)\n1 [Page(name='b', tags=['x'])] 1 z\n1\n" and not kept, x)
    (shop/"app.py").rename(shop/"main.py")
    out, kept = project.build(shop)
    check("a project keeps what the app changed", kept == ["used.db"] and (out/"used.db").read_text() == "emptyx"
          and (out/"main.py").is_file() and not (out/"app.py").exists(), kept)
    before = (out/"core/price_list.py").read_text()
    for label, name, text, message in [
        ("mistake", "core/priceList.nl", "function f(intA, intB) { intB = intC; }", "priceList.nl: line 1: intC does not exist"),
        ("program", "core/priceList.nl", "printLine 1;", "holds definitions"),
        ("same name twice", "core/price_list.py", "", "already there"),
        ("other target", "project.nl", "target csharp;", "C# is next"),
        ("no target", "project.nl", "", "one line"),
    ]:
        old = (shop/name).read_text() if (shop/name).exists() else None
        (shop/name).write_text(text)
        try:
            project.build(shop)
            check("rejects a project: " + label, False)
        except LangError as e:
            check("rejects a project: " + label, message in str(e) and (out/"core/price_list.py").read_text() == before, e)
        (shop/name).unlink() if old is None else (shop/name).write_text(old)
    pair = d/"pair"         # files that use each other
    (pair/"core").mkdir(parents=True)
    for name, text in {"project.nl": "target python;", "core/__init__.py": "", "top.nl": "function twice(intA, intB) { intB = intA * 2; }",
                       "high.nl": "using top; function four(intA, intB) { intATwice()Twice(intB); }",
                       "core/lines.nl": """enum place { Code, Rest }
model cut { stringCode; placeNow = place.Rest; function long(intOut) { self.stringCodeLength(intOut); } }
function cutLine(stringRaw, cutOut) { stringRawBefore(";", stringCode); cutOut(stringCode); }
function hidden(intA, intB) { intB = intA + 1; }""",
                       "core/more.nl": """using lines;
from lines using hidden as shown;
model row { cutFirst; }
model part { intCode; stringCode; }
function partOf(cutA, partB) { partB(1, cutA.stringCode); }
function readRow(stringRaw, rowOut) { stringRawCutLine(cutNew)Failed(stringWhy) { cutNew(stringWhy); } rowOut(cutNew); }
function size(cutOne, intOut) { cutOne.long()Shown(intOut); }""",
                       "core/last.nl": "from more using readRow; function go(stringRaw, intOut) { stringRawReadRow(rowA); rowA.cutFirst.long(intOut); }",
                       "app.py": """from core.lines import Cut, Place
from core.more import part_of, read_row, size
from core.last import go
from high import four
print(read_row("G1;x").first, read_row("G1").first.code, size(Cut("abc")), go("abcd;"), four(3), read_row("a;").first.now is Place.REST, part_of(Cut("x")))
"""}.items():
        (pair/name).write_text(text)
    out, kept = project.build(pair)
    x = subprocess.run([sys.executable, "app.py"], cwd=out, capture_output=True, text=True)
    check("files of a project use each other", x.stdout == 'Cut(Code=G1, Now=Rest) there is no ";" in the text 4 4 12 True Part(Code=1, Code=x)\n', x)
    check("the helpers are written once", "def int32" in (out/"core/nl_helpers.py").read_text() and "def " not in (out/"core/last.py").read_text().replace("def go", ""))
    for label, name, text, message in [
        ("the name of the helpers", "core/nl_helpers.py", "", "rename yours"),
        ("a circle", "core/lines.nl", "using more;", "circle"),
    ]:
        old = (pair/name).read_text() if (pair/name).exists() else None
        (pair/name).write_text(text)
        try:
            project.build(pair)
            check("rejects a project: " + label, False)
        except LangError as e:
            check("rejects a project: " + label, message in str(e), e)
        (pair/name).unlink() if old is None else (pair/name).write_text(old)
    (d/"full").mkdir(); (d/"full/a.txt").write_text("mine")
    try:
        project.build(shop, d/"full")
        check("a project leaves other folders alone", False)
    except LangError as e:
        check("a project leaves other folders alone", "not from a build" in str(e) and (d/"full/a.txt").read_text() == "mine", e)

    for label, source, message in [
        ("without the target", None, "start the file with target csharp;"),
        ("unknown namespace", "using System.OI;", "did you mean System.IO?"),
        ("typo in a type", 'printLine Fil.Exists("a");', "did you mean File?"),
        ("typo in a name", 'printLine File.ReadAllTxt("a");', "did you mean ReadAllText?"),
        ("missing using", "netWatch = Stopwatch();", "add using System.Diagnostics; at the top"),
        ("in two namespaces", "using System.Threading; using System.Timers; netT = Timer();", "from System.Threading using Timer;"),
        ("wrong input", "printLine File.ReadAllText(5);", "takes (string path) or"),
        ("too few inputs", "netA = FileInfo();", "FileInfo takes (string fileName), not ()"),
        ("missing brackets", 'printLine File.ReadAllText;', "needs ( )"),
        ("brackets on a value", 'netA = FileInfo("a"); printLine netA.Length();', "leave out ( )"),
        ("object needed", "printLine FileInfo.Length;", "make it first"),
        ("type needed", 'netD = DateTime(2030, 1, 1); printLine netD.Now;', "write DateTime.Now"),
        ("wrong type", 'intA = File.ReadAllText("a"); printLine intA;', "cannot hold a string"),
        ("maybe nothing", 'stringA = Environment.GetEnvironmentVariable("A"); printLine stringA;', "name it string?A"),
        ("maybe nothing in print", 'printLine Environment.GetEnvironmentVariable("A");', "may give nothing"),
        ("nothing back", 'stringA = File.Delete("a"); printLine stringA;', "gives nothing back"),
        ("net name for text", 'netA = File.ReadAllText("a");', "name it like stringA"),
        ("other type in a net name", 'netA = FileInfo("a"); netA = DirectoryInfo("a");', "holds a FileInfo"),
        ("missing net name", "netA.Start();", "make it first"),
        ("fixed value", 'netA = FileInfo("a"); netA.Name = "b";', "cannot be changed"),
        ("second way to print", 'Console.WriteLine("a");', "use printLine"),
        ("event", "AppDomain.CurrentDomain.ProcessExit = 3;", "cannot use those yet"),
        ("in a function", 'function f(stringA, stringOut) { stringOut = File.ReadAllText(stringA); }', "not allowed in a function"),
        ("own model with its name", 'model file { intN; } printLine File.Exists("a");', "give yours another name"),
        ("unset when it fails", 'netA = StreamReader("a")Failed() { printLine 1; } printLine netA.ReadToEnd();', "netA has no value when this fails"),
        ("read before it is set", 'netA = StreamReader("a")Failed() { printLine netA.ReadToEnd(); netA = StreamReader("b"); }', "has no value yet"),
        ("empty Failed", 'File.Delete("a")Failed() { }', "say what to do when it fails"),
        ("dot left out", 'printLine File.ReadAllText("a")PadLeft(9);', "write .PadLeft with a dot"),
        ("needless alias", "using System.Text as t;", "leave out 'as t'"),
        ("py name", 'pyA = FileInfo("a");', "target python"),
        ("object in text", 'stringA = "Now " + DateTime.Now; printLine stringA;', "cannot use + on string and DateTime"),
        ("net name outside its block", 'if(File.Exists("a")) { netA = FileInfo("a"); } printLine netA.Name;', "does not exist here"),
    ]:
        head = "target csharp;\nusing System;\nusing System.IO;\n"
        if source is None:
            head, source = "", "using System.IO;"
        try:
            compile_source(head + source, "csharp", d)
            check(f"rejects .NET: {label}", False)
        except LangError as e:
            check(f"rejects .NET: {label}", message in str(e), e)
    out = compile_source((here/"modules.nl").read_text(), "csharp", here)
    (d/"Program.cs").write_text(out)
    (d/"t.csproj").write_text(PROJ)
    (d/"NuGet.config").write_text("<configuration><packageSources><clear /></packageSources></configuration>")
    b = sh(["dotnet", "build", str(d/"t.csproj"), "-o", str(d/"out"), "--nologo"])
    x = sh(["dotnet", str(d/"out"/"t.dll")])
    check("module in C#", x.stdout == "[12, 20]\n", (b.stdout[-800:], x))
    pet = "model pet {{ stringName; intAge; function f(petOther, boolOut) {{ {} }} }}\n"
    rejects("typed self", pet.format("boolOut = petSelf.intAgeOver(1);"))
    rejects("this for the model", pet.format("boolOut = this.intAgeOver(1);"))
    rejects("self outside a model", "intA = self.intB; printLine intA;")
    rejects("self in a plain function", "function f(intA, intB) { intB = self.intA; }")
    rejects("self as a type name", "model self { intA; }")
    both("self", pet.format("boolOut = selfEquals(petOther) and self.intAgeOver(1);") +
         'petA("Rex", 3); printLine petA.f(petA);', "true\n")
    both("dividing and pipes", open(here/"tests/pipes.nl", encoding="utf-8").read(), open(here/"tests/pipes.txt", encoding="utf-8").read())
    both("within", "function twice(intA) { return this * 2; }\nlistIntA(-1, 0, 5, 6); listIntAEach() { if(thisWithin(0, 5)) { printLine this; } }\n"
         "intB = 3; if(intBTwice()Within(6, 7)) { printLine 1; } if(intB(+1)Within(5, 9)) { printLine 2; } else { printLine 3; }\n"
         "doubleC = 0.3; if(doubleC(*3)Near(0.9, 0.001) and doubleCWithin(0.1, intB)) { printLine 4; } boolD = intBWithin(1, 3); printLine boolD;\n"
         "if(intBOver(3)) { printLine 5; } elseIf(intBWithin(3, 5)) { printLine 6; }\n", "0\n5\n1\n3\n4\ntrue\n6\n")
    pet = ("function shout(stringText, stringOut) { stringOut = stringText + \"!\"; }\nmodel pet { stringName; "
           "function older(petOut) { petOut = self; petOut.stringName(+\"+\"); } function label(stringOut) { stringOut = self.stringName; } }\n"
           "petA(\"Rex\"); listPetAll(petA);\n")
    both("own functions", pet + "printLine petA.older().older().label()Shout(); printLine petA.older()\n    .label();\n"
         "listPetAllEach(label, printLine); listPetAllEach(older().label()Shout(), printLine);", "Rex++!\nRex+\nRex\nRex+!\n")
    for label, line in {"capital own function": "printLine petA.Label();", "capital in a chain": "printLine petA.older()Label();",
                        "dot and capital in a chain": "printLine petA.older().Label();", "small without a dot": "printLine petA.older()label();",
                        "dot before an action": "printLine petA.label().Length();", "dot before a function": "printLine petA.label().Shout();",
                        "capital own function in Each": "listPetAllEach(Label, printLine);",
                        "field of an answer": "printLine petA.older().stringName;"}.items():
        rejects(label, pet + line)
    # Only the helpers a program uses are written, with the ones those need.
    for source, sharp, py in (
            ("intA = 1; printLine intA;", [], []),
            ("intA = 7; printLine intA / 2;", ["Fin", "Divide", "Text", "Number"], ["fin", "divide", "number_text", "text"]),
            ("intA = 7; intADivMod(2, intQ, intR); printLine intQ + intR;", ["Quotient", "Remainder"], ["int32", "remainder", "quotient"]),
            ("doubleA = 7; printLine doubleA / 2;", ["Fin", "Divide", "Text", "Number"],
             ["fin", "divide", "number_text", "text"])):
        cs, python = compile_source(source, "csharp"), compile_source(source, "python")
        check("only used C# helpers: " + source,
              [n for n in csharp.METHODS if re.search(rf"static [^(]*\b{n}\(", cs)] == sharp, cs)
        check("only used Python helpers: " + source, re.findall(r"^def (\w+)", python, re.M) == [*py, "main"], python)
    window = d/"half.nl"        # the window's own code shares the helpers of the domain file
    window.write_text("""target csharp;
using winui;
window half {
    numberbox intParts { stringLabel = "Parts"; intDefault = 8; }
    bar intShown("Half", "parts");
    onChange() { intShown = intParts / 2 | Round; }
}
""")
    from winui import render
    files = render(window)[1]
    check("window code gets its helpers", "Rt.Divide(" in files["MainWindow.xaml.cs"]
          and "static double Divide(" in files["Logic.g.cs"] and "ToInt" not in files["Logic.g.cs"], files["Logic.g.cs"])
    check("no empty helper class", "Rt" not in compile_source("printLine 1;", "csharp"))
    library = compile_source(planning, "csharp", library=True)
    check("WinUI generated source current", library == (here/"tutorial/JobPlanner/Planning.g.cs").read_text(encoding="utf-8"))
    (d/"Planning.g.cs").write_text(library, encoding="utf-8")
    (d/"Program.cs").write_text("""
using System;
foreach (Timing plan in new Timing[] { new Single(), new Fixture() })
{
    foreach (int count in new[] { -10, 0, 1001 })
    {
        try { plan.Minutes(Operation.Pocket, count); return 1; }
        catch (ArgumentException e) when (e.Message.Contains("intParts")) { }
    }
    try { plan.Minutes((Operation)999, 8); return 2; }
    catch (ArgumentOutOfRangeException) { }
    foreach (int count in new[] { 1, 4, 8, 1000 })
        Console.WriteLine(plan.Minutes(Operation.Pocket, count));
}
return 0;
""")
    b = sh(["dotnet", "build", str(d/"t.csproj"), "-o", str(d/"out"), "--nologo"])
    x = sh(["dotnet", str(d/"out"/"t.dll")]) if not b.returncode else b
    check("direct C# timing contracts", not x.returncode and
          x.stdout.splitlines() == ["13","34","62","7006","22","34","50","4018"], x)
with tempfile.TemporaryDirectory() as temp:
    from nl import generate
    from winui import render
    import xml.etree.ElementTree as ET
    d = pathlib.Path(temp)
    for file in ("window.nl", "planning.nl"):
        (d/file).write_bytes((here/"tutorial"/file).read_bytes())
    project = generate(d/"window.nl")
    check("two NL inputs generate WinUI", project.name == "JobPlanner.csproj"
          and (project.parent/"app.manifest").is_file())
    for file in ("App.xaml", "MainWindow.xaml", "JobPlanner.csproj", "app.manifest"):
        ET.parse(project.parent/file)
    original = (d/"window.nl").read_text()
    for label, old, new in [
        ("number type", "numberbox intParts", "numberbox stringParts"),
        ("enum default", "operation.Pocket", "operation.Bore"),
        ("duplicate binding", "text stringDetail;", "text stringSummary;"),
        ("unknown event input", "intPartsEstimate", "intUnknownEstimate"),
        ("invalid dimension", "intWidth = 760", "intWidth = -1"),
        ("unused event value", 'stringUnit = " parts";', 'stringUnit = " parts"; stringUnt = "x";'),
    ]:
        (d/"window.nl").write_text(original.replace(old, new))
        try:
            render(d/"window.nl")
            check("rejects UI " + label, False)
        except LangError:
            check("rejects UI " + label, True)
    (d/"window.nl").write_text(original)
    try:
        generate(d/"window.nl", d)
        check("protect source directory", False)
    except LangError:
        check("protect source directory", True)
    (d/"other.nl").write_text((here/"tutorial/double.nl").read_text()
                              .replace('"Number"', '"A & B"'))
    name, other = render(d/"other.nl")
    (d/"steps.nl").write_text((here/"tutorial/double.nl").read_text().replace(
        "intDoubled = intValue * 2;", "intDoubled = intValue; intDoubled(*2); loop(1, 2) { intDoubled(+this); }"))
    check("steps and loops in a window", "intDoubled * 2" in render(d/"steps.nl")[1]["MainWindow.xaml.cs"])
    check("independent click handler", name == "DoubleNumber" and "Run_calculate" in other["MainWindow.xaml.cs"]
          and "A &amp; B" in other["MainWindow.xaml"] and "JobPlanner" not in "".join(other.values()))
    host = d/"events"
    host.mkdir()
    (host/"test.csproj").write_text(PROJ)
    (host/"NuGet.config").write_text("<configuration><packageSources><clear /></packageSources></configuration>")
    for file in ("Logic.g.cs", "MainWindow.xaml.cs"):
        (host/file).write_bytes((project.parent/file).read_bytes())
    (host/"PlannerEvents.cs").write_bytes((here/"tests/PlannerEvents.cs").read_bytes())
    b = sh(["dotnet", "build", str(host/"test.csproj"), "-o", str(d/"out"), "--nologo"])
    x = sh(["dotnet", str(d/"out"/"test.dll")]) if not b.returncode else b
    check("generated C# events, errors and reset", not x.returncode and x.stdout == "ok\n", x)
from tests import guide
count, wrong = guide.run(here)
check(f"all {count} programs in the guide", not wrong, "\n".join(wrong))
sys.exit(1 if failed else 0)
