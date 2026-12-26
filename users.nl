target csharp, python;

model user {
    stringName;
    intAge;
    string?Email;          // optional
    intVisits = 1;         // default value

    // Methods are pure: userSelf is a copy, and the last value is the result.
    function birthday(userResult) {
        userResult = userSelf;
        userResult.intAgeAdd(1);
    }
}

userBuyer("Ann", 30);
userBuyerPrint();

userBuyer.Birthday(userOlder);       // Ann is unchanged, userOlder is 31
userOlder.intAgePrint();
userBuyer.intAgePrint();

userBuyer.Birthday(userBuyer);       // now change Ann herself
ifUserBuyerEquals(userOlder) {
    stringNote = "same";
    stringNotePrint();
}

userBuyer.string?Email = "ann@example.com";
ifUserBuyer.string?EmailHasValue() {
    userBuyer.string?EmailPrint();
}

userGuest;
userGuest.stringName = "Guest";
userGuest.string?EmailOr("no email", stringShown);
stringShownPrint();
userGuestPrint();
