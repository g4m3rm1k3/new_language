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
listIntBigOver10For(this(+5));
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


model user {
    stringName;
    intAge;
    string?Email;          // optional
    intVisits = 1;         // default value

    // Methods are pure: userSelf is a copy, and the last value is the result.
    function birthday(userResult) {
        userResult = userSelf;
        userResult.intAge(+1);
    }
}

userBuyer("Ann", 30);
printLine userBuyer;

userBuyer.Birthday(userOlder);       // Ann is unchanged, userOlder is 31
printLine userOlder.intAge;
printLine userBuyer.intAge;

userBuyer.Birthday(userBuyer);       // now change Ann herself
if(userBuyerEquals(userOlder)) {
    stringNote = "same";
    printLine stringNote;
}

userBuyer.string?Email = "ann@example.com";
if(userBuyer.string?EmailHasValue()) {
    printLine userBuyer.string?Email;
}

userGuest;
userGuest.stringName = "Guest";
userGuest.string?EmailOr("no email", stringShown);
printLine stringShown;
printLine userGuest;


// One-line form: "this" is the value being tested.
stringText;
stringTextRead("Enter a number: ");
stringTextInt(int?Number);
intUserInput;
int?NumberOr(0, intUserInput);

if(intUserInputOver(10)) { printLine intUserInput; }
elseIf(intUserInputOver(5)) { intUserInput = intUserInput + 1; }
else { printLine intUserInput; }
printLine intUserInput;

// Block form
if(intUserInputOver(10)) {
    stringSize = "big";
    printLine stringSize;
}
elseIf(intUserInputOver(5)) {
    stringSize = "medium";
    printLine stringSize;
}
else {
    stringSize = "small";
    printLine stringSize;
}
