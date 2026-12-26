function withdraw(intA, intB, intOut) { intOut = intA - intB; }
function shout(stringA, stringOut) { stringOut = stringA + "!"; }
function price(intP, intOut) { intOut = intP * 90 / 100 | Round; }
function half(intN) { return this / 2 | Floor; }
intTotal = 7;
printLine intTotal / 2;
printLine 6 / 2;
intHalf = intTotal / 2 | Round; printLine intHalf;
printLine intTotal / 2 | Floor;
printLine intTotal / 2 | Ceiling | Withdraw(1);
printLine (intTotal / 2 | Floor) * 10;
printLine "a" + "b" | Shout | Length;
doubleX = 5 / 2; printLine doubleX;
doubleY = 2.0 * 8 | Sqrt; printLine doubleY;
printLine intTotalPrice(); printLine intTotalHalf();
listIntA(3, 5); listIntAEach(intP => intP / 2 | Round, printLine);
listIntAEach() { printLine this / 2 | Round; }
listIntAEach(intP => intP * 2 - 9 | Abs, this); printLine listIntA;
if(intTotalOver(intTotal / 2 | Round)) { printLine "yes"; }
printLine -7 / 2 | Floor; printLine 2.5 | Round;
intTotalDivMod(2, intQ, intR); printLine intQ; printLine intR;
