target csharp, python;

// Your own function: works on any listInt. The last value is the result.
function keepOver(listIntItems, intLimit, listIntResult) {
    listIntItemsEach(intItem) {
        if(intItemOver(intLimit)) {
            listIntResultAdd(intItem);
        }
    }
}

// Fees: keep prices over 10, add 5, total them
listIntPrices(5, 12, 20);
listIntPricesKeepOver(10, listIntBigOver10);
listIntBigOver10For(this = this + 5);
listIntBigOver10Sum(intTotal);
printLine intTotal;                          // 42

// Ranges: start, end, step
listIntPricesFor(end, 0, -1);
listIntPricesFor(printLine this);          // 20 12 5

// Copy with a lambda; the original is untouched
listIntPricesFor(0, end, 1);
listIntPricesFor(intPrice => intPrice * 2, listIntDoubled);
printLine listIntDoubled;                    // [10, 24, 40]
printLine listIntPrices;                     // [5, 12, 20]

// User input
stringAgeRead("How old are you? ");
stringAgeInt(int?Age);
if(int?AgeHasValue()) {
    int?Age(+1);
    printLine int?Age;
}
int?AgeOr(0, intShown);
printLine intShown;

// Keep asking, at most 3 times
stringAnswer;
stringAnswerEquals("quit") untilMax(3) {
    stringAnswerRead("Type quit to stop: ");
    printLine stringAnswer;
}
