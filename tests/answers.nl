// Answers used directly, chained, put back with this, and given to a lambda.
function withdraw(intBalance : > 0, intAmount : > 0 <= intBalance, intResult : >= 0) { intResult = intBalance - intAmount; }
function isLarge(intA, boolOut) { boolOut = intAOver(50); }
function price(intEach, intCount : > 0 ?? 2, intOut) { intOut = intEach * intCount; }
model point { doubleX; doubleY;
  function to(pointOther, pointOut) { pointOut(pointOther.doubleX - pointSelf.doubleX, pointOther.doubleY - pointSelf.doubleY); }
  function size(doubleOut) { doubleSquares = pointSelf.doubleX * pointSelf.doubleX + pointSelf.doubleY * pointSelf.doubleY; doubleSquaresSqrt(doubleOut); }
  function gap(pointOther, doubleOut) { pointSelf.To(pointOther)Size(doubleOut); } }
intWallet = 100;
printLine intWalletWithdraw(30);
printLine intWalletWithdraw(30)Withdraw(20);
intWalletWithdraw(30)Withdraw(20, intLeft); printLine intLeft;
intWalletWithdraw(30, intLeft => printLine intLeft);
intWalletWithdraw(30)Withdraw(5, intX => intXWithdraw(5, intRest)); printLine intRest;
printLine intWallet;
loop(1, 3) { intWalletWithdraw(10, this); print intWallet; print " "; } printLine;
intWalletWithdraw(1)Withdraw(9, this); printLine intWallet;
intTotal = intWalletWithdraw(10) * 2 + intWalletPrice(); printLine intTotal;
if(intWalletWithdraw(30)Over(20) and intWalletWithdraw(30)Equals(30)) { printLine "thirty"; }
if(intWalletIsLarge()) { printLine "large"; } elseIf(intWalletWithdraw(1)Under(9)) { printLine "no"; } else { printLine "?"; }
intWalletWithdraw(10)IsLarge(boolBig); printLine boolBig;
pointA(0, 0); pointB(3, 4);
printLine pointA.To(pointB)Size(); printLine pointA.Gap(pointB); printLine pointA.To(pointB);
if(pointA.To(pointB)Size()Near(5, 0.001)) { printLine "five"; }
doubleHalf = pointA.Gap(pointB) / 2; printLine doubleHalf; doubleHalfRound(intR); printLine intR;
printLine doubleHalfFloor()Withdraw(1); doubleHalfFloor()DivMod(2, intQ, intM); printLine intQ + intM;
listIntL(5, 6, 7); printLine listIntLSum() + listIntLLength(); listIntLEach(intV => intVWithdraw(1), listIntM); printLine listIntM;
listIntLEach() { thisWithdraw(2, this); print this; } printLine;
int?N; printLine int?NOr(3) * 2; stringT = "abc"; printLine stringTLength(); intA2 = -4; printLine intA2Abs(); intA2Abs(this); printLine intA2;
if(intA2Over(1)) { intA2Withdraw(1, this); } printLine intA2;
listIntLEach(intP => intWalletWithdraw(intP, intW2 => print intW2)); printLine;
listIntLEach(intP => intWalletWithdraw(intP, intW2 => printLine intW2));
stringS("left: ", +intWalletWithdraw(10)); printLine stringS; pointB.doubleX(+pointA.Gap(pointB)); pointB.doubleXSqrt(this); printLine pointB;
