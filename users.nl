target csharp, python;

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
