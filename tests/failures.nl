enum size { Small, Big }
model pet {
    stringName; intAge = 1;
    function older(intYears, petOut) {
        if(intYearsUnder(0)) { fail "Cannot get younger"; }
        petOut = self; petOut.intAge(+intYears);
    }
}
function withdraw(intBalance, intAmount : > 0, intLeft) {
    if(intAmountOver(intBalance)) { fail "Not enough money"; }
    intLeft = intBalance - intAmount;
}
function half(intN, doubleOut) { if(this(%2)Equals(1)) { fail "odd"; } else { doubleOut = intN / 2; } }
function never(intN, intOut) { fail "never"; }
function pay(intBalance, intPrice, intLeft) {
    intBalanceWithdraw(intPrice, intLeft)Failed(stringWhy) { fail "Could not pay: " + stringWhy; }
}
function safe(intBalance, intPrice, intLeft) {
    intBalanceWithdraw(intPrice, intLeft)Failed() { return -1; }
}
function parts(intN, listIntOut) { if(intNOver(3)) { fail "too many"; } loop(1, intN) { listIntOutAdd(this); } }
function grow(sizeA, sizeOut) { if(sizeAEquals(size.Big)) { fail "already big"; } else { sizeOut = size.Big; } }
example withdraw(5, 9) fails;
example withdraw(5, -1) fails;
example pay(5, 2) = 3;
intWallet = 100;
intWalletWithdraw(500, intA)Failed(stringWhy) { printLine stringWhy; intA = 7; }
printLine intA;
intWalletWithdraw(-1, intA)Failed(stringWhy) { printLine stringWhy; }
printLine intA;
intWalletWithdraw(30, intA)Failed(stringWhy) { printLine "wrong"; }
printLine intA;
intWalletWithdraw(30)Withdraw(100, intA)Failed(stringWhy) { printLine "second: " + stringWhy; }
intWalletWithdraw(10, this)Failed() { printLine "wrong"; }
printLine intWallet;
intWalletWithdraw(500, intLeft => printLine intLeft)Failed(stringWhy) { printLine "lambda: " + stringWhy; }
intWalletWithdraw(40, intLeft => printLine intLeft)Failed(stringWhy) { printLine "wrong"; }
intWalletPay(500, intA)Failed(stringWhy) { printLine stringWhy; }
printLine intWalletSafe(500);
printLine intWalletWithdraw(500)Or(0);
printLine intWalletWithdraw(20)Or(0);
printLine intWalletWithdraw(500)Or(5)Withdraw(1);
printLine intWalletWithdraw(500)Withdraw(1)Or(-2);
intWalletWithdraw(500)Or(8, intB); printLine intB;
intWalletWithdraw(500)Or(9, intC => printLine intC);
intWalletWithdraw(500)Or(intWallet * 2, this); printLine intWallet;
printLine intWallet * 2 | Withdraw(500) | Or(1);
intOdd = 3; printLine intOddHalf()Or(1); printLine intWalletHalf()Or(1);
if(intWalletWithdraw(500)Or(0)Over(5)) { printLine "wrong"; } else { printLine "not over"; }
if(intWalletWithdraw(500)Or(0)Equals(0) and intOddNever()Or(4)Equals(4)) { printLine "both"; }
stringText("left: ", +intWalletWithdraw(500)Or(3)); printLine stringText;
petRex("Rex");
petRex.older(-1, petRex)Failed(stringWhy) { printLine petRex.stringName + ": " + stringWhy; }
petTom("Tom", 9);
printLine petRex.older(-1)Or(petTom);
printLine petRex.older(2)Or(petTom);
petRex.older(-1)Or(petRex).older(1, petNew)Failed() { petNew = petTom; }
printLine petNew;
sizeS = size.Big; sizeSGrow()Or(size.Small, sizeS); printLine sizeS;
listIntNone(0); intFive = 5; listIntGot = if(intFiveOver(9), listIntNone)Else(listIntNone);
intFiveParts()Or(listIntNone, listIntGot); listIntGotAdd(1); printLine listIntGot; printLine listIntNone;
listIntAmounts(30, 500, 20);
listIntAmountsEach(intV => intV, listIntCopy);
listStringBad();
listIntAmountsEach() { intWalletWithdraw(this, intWallet)Failed(stringWhy) { stringLine(stringWhy, +": ", +this); listStringBadAdd(stringLine); } }
printLine intWallet; printLine listStringBad; printLine listIntCopy;
listIntAmountsEach(Never()Or(2), printLine);
loop(1, 2, intRow) { intRow::intSeen(+1); intWalletWithdraw(500, intSeen)Failed() { intSeen(+intRow); } if(intSeenHasValue()) { printLine intSeen; } }
int?Maybe = 4; intWalletWithdraw(500, intA)Failed() { int?Maybe = 5; }
if(int?MaybeHasValue()) { printLine int?Maybe; }
intWalletWithdraw(500, intA)Failed(stringWhy) {
    intWalletWithdraw(-5, intA)Failed(stringWhy2) { printLine stringWhy + ", " + stringWhy2; intA = 0; }
}
printLine intA;
