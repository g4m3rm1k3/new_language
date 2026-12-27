// Not is the opposite of Equals, and Round can keep decimals.
enum size { Small, Medium, Large }
model pet { stringName; intAge; }
stringKey = "a"; intAge = 7; sizeShirt = size.Small; int?Seats = 4;
if(stringKeyNot("")) { printLine "a key"; }
if(stringKeyNot("a")) { printLine "wrong"; } else { printLine "it is a"; }
if(sizeShirtNot(size.Large)) { printLine "not large"; }        // no else needed
if(intAge(%2)Not(0) and intAgeNot(9)) { printLine "odd"; }
if(stringKeyUpper()Not("a")) { printLine "a capital"; }
if(int?SeatsHasValue() and int?SeatsNot(5)) { printLine int?Seats; }
boolOther = stringKeyNot("b"); printLine boolOther;
boolSame = true; if(boolOtherNot(boolSame)) { printLine "wrong"; }
printLine if(intAgeNot(7), "other")Else("seven");
listStringNames("Ann", "", "Bob"); listStringNamesWhere(Not(""), listStringFound); printLine listStringFound;
listIntA(1, 2, 3); listIntB(1, 2); if(listIntANot(listIntB)) { printLine "other lists"; }
printLine listIntAEvery(thisNot(4)); printLine listIntAWhere(intX => intXNot(2));
petA("Rex", 3); petB("Rex", 4); if(petANot(petB)) { printLine "other pets"; }
if(petA.stringNameNot("Tom") or petA.intAgeNot(3)) { printLine "not Tom"; }

doublePrice = 2.675;
printLine doublePriceRound(2);
printLine doublePriceRound();
doublePriceRound(1, doubleShort); printLine doubleShort;
doublePriceRound(intWhole); printLine intWhole;
printLine 10 / 3 | Round(3);
listDoubleAll(1.005, -2.675, -0.001, 0.1, 5, 1e-7, 123456789.987654321, 1e20, 0.045);
listDoubleAllEach(Round(2), printLine);
doublePriceRound(2)AtMost(2, doubleLow); printLine doubleLow;
doublePriceRound(1, this); printLine doublePrice;
if(doublePriceRound(1)Over(2.6)) { printLine "over"; }
