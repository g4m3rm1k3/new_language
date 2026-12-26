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
print userBuyer;

userBuyer.Birthday(userOlder);       // Ann is unchanged, userOlder is 31
print userOlder.intAge;
print userBuyer.intAge;

userBuyer.Birthday(userBuyer);       // now change Ann herself
ifUserBuyerEquals(userOlder) {
    stringNote = "same";
    print stringNote;
}

userBuyer.string?Email = "ann@example.com";
ifUserBuyer.string?EmailHasValue() {
    print userBuyer.string?Email;
}

userGuest;
userGuest.stringName = "Guest";
userGuest.string?EmailOr("no email", stringShown);
print stringShown;
print userGuest;
