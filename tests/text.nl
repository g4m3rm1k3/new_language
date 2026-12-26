// Looking in text, and cutting it.
function clean(stringRaw, stringOut) { stringRawTrim()Upper(stringOut); }
function comment(stringRaw, stringOut) { stringRawAfter(";")Trim(stringOut); }

stringRow = "  g1 x5 ; Move over;  ";
printLine "[" + stringRowTrim() + "]";
stringRowTrim(stringTidy); printLine stringTidyLength();
printLine stringTidyUpper(); printLine stringTidyLower();
printLine stringRowClean();
printLine stringTidyBefore(";") + "|" + stringTidyAfter(";");
printLine stringTidyBefore(";")Trim()Split(" ");
printLine stringTidyBefore("Move ov")Length();
printLine stringTidyBefore("%")Or(stringTidy);
printLine stringTidyAfter("%")Or("none");
stringTidyAfter("%", stringRest)Failed(stringWhy) { stringRest = ""; printLine stringWhy; }
printLine stringRest + "!";
stringTidyRemoveStart("g1")Trim()RemoveEnd(";", stringMid); printLine stringMid;
printLine stringTidyRemoveStart("x") + stringTidyRemoveEnd("x");
stringTidyTrim()RemoveStart("g1 ", this); printLine stringTidy;

// tests
if(stringTidyStartsWith("x5")) { printLine "starts"; }
if(stringTidyStartsWith("X5")) { printLine "wrong"; }
if(stringTidyEndsWith(";") and stringTidyHas("over")) { printLine "ends"; }
printLine stringTidyHas("nothing");
stringTidyHas("", boolAny); printLine boolAny; printLine stringTidyBefore("") + "|";
printLine stringRowComment();
printLine if(stringTidyHas("x5"), "yes")Else("no");
printLine stringTidyTrim()StartsWith("x");

// in lists
listStringRows(" (one)", "two ", "(three)", "");
listStringRowsEach(Trim, this); printLine listStringRows;
listStringRowsWhere(StartsWith("("), listStringNotes); printLine listStringNotes;
printLine listStringRowsWhere(thisEndsWith(")"));
printLine listStringRowsAny(Has("w"));
listStringRowsWhere(stringRow => stringRowHas("t") and stringRowHas("("))Each(printLine);
listStringNotesEach(stringNote => stringNoteRemoveStart("(")RemoveEnd(")"), this); printLine listStringNotes;
listStringRowsEach(Upper, printLine);
printLine "a" + "b" | Upper;

// letters outside English, and a name that only looks like an action
stringMass = "maßé"; if(stringMassUpper()Equals("MAßÉ")) { printLine "one letter stays one"; }
stringUpper = "x"; printLine stringUpper;
model row { stringText; } rowA("  hi "); rowA.stringTextTrim(this); printLine rowA;
string?Maybe = " m "; if(string?MaybeHasValue()) { printLine string?MaybeTrim(); }
