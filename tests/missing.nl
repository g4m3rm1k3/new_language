// ? on what goes into a function and on what comes out. The same in every place: a value, or null.
enum size { Small, Large }
model pet { stringName; int?Age; }
interface greeter { function greet(string?Name, stringOut); }
model robot implements greeter {
    intId;
    function greet(string?Name, stringOut) { stringOut = "Hello " + string?NameOr("you"); }
    function owner(string?Out) { if(self.intIdOver(5)) { string?Out = "Ann"; } }
}

// Leave it out, or give null, or give a value.
function compare(intId, int?Against, intOut) {
    if(int?AgainstHasValue()) { intOut = intId - int?Against; } else { intOut = intId; }
}
// A rule is only for a value: missing stays missing, and a bad value fails or becomes -1.
function limit(intId, int?Most : > 0 ? fail "Most must be above 0", intOut) { return int?MostOr(100); }
function repair(intId, int?Most : > 0 ? -1, intOut) { return int?MostOr(100); }
// Two that may be missing, and one with a default.
function mix(intId, int?B, double?C, intD ?? 4, stringOut) {
    stringOut("b ", +int?BOr(0), +" c ", +double?COr(0.5), +" d ", +intD);
}
// The first one may be missing too.
function orZero(int?N, intOut) { return int?NOr(0); }
function label(size?Coat, stringOut) { stringOut = "none"; if(size?CoatHasValue()) { stringOut("", +size?Coat); } }

// An answer that may be missing.
function half(intId, int?Out) { if(intId(%2)Equals(0)) { int?Out = intId / 2 | Floor; } }
function above(intId, intLow, int?Out : < 1000 ? 999) { if(intIdOver(intLow)) { int?Out = intId; } }
function named(intId, pet?Out) {
    if(intIdEquals(1)) { pet?Out("Rex", null); }
    elseIf(intIdEquals(2)) { return null; }
    elseIf(intIdEquals(3)) { petMade("Tom", 4); return petMade; }
}
function again(intId, pet?Out) { return intIdNamed(); }
function strict(intId, int?Out) { if(intIdUnder(0)) { fail "below 0"; } if(intIdOver(5)) { int?Out = intId; } }
function ageOf(intId, int?Out) { intIdNamed(pet?One); if(pet?OneHasValue()) { int?Out = pet?One.int?Age; } }
function older(intId, pet?Old, intOut) { if(pet?OldHasValue()) { pet?Old.int?Age = 50; intOut = 50; } else { intOut = 0; } }

example compare(5) = 5;
example compare(5, null) = 5;
example compare(5, 2) = 3;
example orZero(null) = 0;
example above(5, 9) = null;
example above(5, 3) = 5;
example strict(-1) fails;

intTen = 10;
intTenCompare(3, intLeft); printLine intLeft;
intTenCompare(intLeft); printLine intLeft;
printLine intTenCompare(null);
int?Other;
printLine intTenCompare(int?Other);
int?Other = 4;
printLine intTenCompare(int?Other);
int?Other = null;
printLine int?OtherOr(-1);

printLine intTenLimit();
printLine intTenLimit(7);
intTenLimit(0, intLeft)Failed(stringWhy) { printLine stringWhy; }
printLine intTenRepair(0);
printLine intTenRepair();
printLine intTenMix();
printLine intTenMix(null, 1.5);
printLine intTenMix(2, null, 9);
printLine int?OtherOrZero();
size?Shirt;
printLine size?ShirtLabel();
size?Shirt = size.Large;
printLine size?ShirtLabel();

intTenAbove(20, int?Found);
if(int?FoundHasValue()) { printLine int?Found; } else { printLine "nothing"; }
printLine intTenHalf()Or(0);
printLine intTenAbove(3)Or(0);
printLine intTenAbove(30)Or(0);
intBig = 5000;
printLine intBigAbove(3)Or(0);
if(intTenAbove(3)HasValue()) { printLine "above"; }
intTenAbove(30)Or(7, intLeft); printLine intLeft;

loop(1, 3) {
    thisNamed(pet?One);
    if(pet?OneHasValue()) { printLine pet?One; printLine pet?One.int?AgeOr(0); } else { printLine "no pet"; }
}
intThree = 3;
intThreeAgain(pet?Copy);
pet?Same = pet?Copy;
intThreeOlder(pet?Copy, intLeft);
printLine intLeft;

printLine intThreeOlder();
if(pet?SameHasValue()) { pet?Same.stringName = "Max"; printLine pet?Same; }
if(pet?CopyHasValue()) { printLine pet?Copy; pet?Copy.int?Age = null; printLine pet?Copy; }
printLine intThreeAgeOf()Or(0);

printLine intTenStrict()Or(0);
intLow = -1;
printLine intLowStrict()Or(0);
printLine intThreeStrict()Or(0);
intLowStrict(int?Found)Failed(stringWhy) { int?Found = null; printLine stringWhy; }
printLine int?FoundOr(-5);

robotA(3); robotB(9);
printLine robotA.greet();
printLine robotA.greet("Bob");
printLine robotA.owner()Or("nobody");
printLine robotB.owner()Or("nobody");
