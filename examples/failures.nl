// What to do when something fails.
target csharp, python;

// 1. Each requirement can say why a value is wrong.
function withdraw(intBalance,
                  intAmount : > 0 ? fail "Nothing to take" <= intBalance ? fail "Not enough money",
                  intLeft) {
    intLeft = intBalance - intAmount;
}
example withdraw(100, 30) = 70;
example withdraw(100, 500) fails;
example withdraw(100, 0) fails;

intWallet = 100;

// 2. Failed runs its block when the call fails. intLeft keeps the value it had.
intLeft = intWallet;
intWalletWithdraw(500, intLeft)Failed(stringWhy) {
    printLine "Could not withdraw: " + stringWhy;
}
printLine intLeft;

// 3. Or gives another value when the reason does not matter.
printLine intWalletWithdraw(500)Or(0);
printLine intWalletWithdraw(30)Or(0);

// 4. Carry on after a bad one, and keep a list of what went wrong.
listIntAmounts(30, 500, 20);
listStringProblems();
listIntAmountsEach(intAmount) {
    intWalletWithdraw(intAmount, intWallet)Failed(stringWhy) {
        listStringProblemsAdd(stringWhy);
    }
}
printLine intWallet;
printLine listStringProblems;

// 5. fail also works inside a function, for what a requirement can't say.
function half(intTotal, intOut) {
    if(intTotal(%2)Equals(1)) { fail "It does not split in two"; }
    intOut = intTotal / 2 | Round;
}
intSweets = 7;
intSweetsHalf(this)Failed(stringWhy) { printLine stringWhy; }
