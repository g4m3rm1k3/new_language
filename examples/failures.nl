// What to do when something fails.
target csharp, python;

// 1. A function says why it failed.
function withdraw(intBalance, intAmount : > 0, intLeft) {
    if(intAmountOver(intBalance)) { fail "Not enough money"; }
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
