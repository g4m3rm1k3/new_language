target csharp, python;

// Reject invalid withdrawals. The result must stay within the original balance.
function withdraw(intBalance : > 0, intAmount : > 0 <= intBalance, intResult : >= 0 <= intBalance) {
    intResult = intBalance - intAmount;
}

// Invalid quantities become one. Missing quantities default to two.
function cost(intPrice : >= 0, intQuantity : > 0 <= 100 ? 1 ?? 2, intResult : >= 0) {
    intResult = intPrice * intQuantity;
}

// Null becomes -1. A supplied balance must be positive, even if it is -1.
function canAfford(intBalance: > 0 ?? -1) {
    if(thisEquals(-1)) { return 0; }
    return 1;
}

// Invalid means quit. Missing means ask again. Positive choices pass through.
function menu(intChoice: > 0 ? -1 ?? -2, stringAction) {
    if(thisEquals(-1)) { return "Quit"; }
    if(thisEquals(-2)) { return "Ask again"; }
    return "Continue";
}

// One shared fallback for missing and invalid quantities.
function pack(intSize : > 0, intCount : > 0 ??? 1, intResult) {
    intResult = intSize * intCount;
}

intWallet = 100;
intWalletWithdraw(30, intLeft);
printLine intLeft;                 // 70

intTicket = 8;
intTicketCost(3, intTotal);
printLine intTotal;                // 24
intTicketCost(intTotal);
printLine intTotal;                // 16
int?Count;
intTicketCost(int?Count, intTotal);
printLine intTotal;                // 16
intTicketCost(0, intTotal);
printLine intTotal;                // 8

intTicketPack(-1, intTotal);
printLine intTotal;                // 8
intTicketPack(int?Count, intTotal);
printLine intTotal;                // 8

int?Balance;
int?BalanceCanAfford(intAnswer);
printLine intAnswer;               // 0
int?Balance = 25;
int?BalanceCanAfford(intAnswer);
printLine intAnswer;               // 1
// int?Balance = -1;            // Uncomment both lines to see the requirement fail.
// int?BalanceCanAfford(intAnswer);

int?Choice;
int?ChoiceMenu(stringAction);
printLine stringAction;            // Ask again
int?Choice = 0;
int?ChoiceMenu(stringAction);
printLine stringAction;            // Quit
int?Choice = 3;
int?ChoiceMenu(stringAction);
printLine stringAction;            // Continue
