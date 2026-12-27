// Functions that give nothing back: they only stop what is wrong
model tool {
    stringName;
    double?Size;
    function check(null) {
        if(self.stringNameLength()Equals(0)) { fail "a tool needs a name"; }
    }
    function same(toolOther, null) {
        toolOther.check();
        if(self.stringNameNot(toolOther.stringName)) { fail "not the same"; }
    }
    function named(stringNew, toolOut) { toolOut = self; toolOut.stringName = stringNew; }
}
interface checked { function check(null); }
model job implements checked {
    intHours;
    function check(null) { if(self.intHoursOver(8)) { fail "too long"; } }
}
function positive(intOne : > 0 ? fail "not positive", null) { }
function between(intOne, intLow ?? 1, intHigh ?? 10, null) {
    intOnePositive();
    if(intOneUnder(intLow)) { fail "too low"; } elseIf(intOneOver(intHigh)) { fail "too high"; }
}
function total(listIntAll, intSum) {
    listIntAllEach(Positive);
    listIntAllSum(intSum);
}
function ready(listToolAll, null) { listToolAllEach(check); }
function start(stringWho, checkedOne, stringOut) { checkedOne.check(); stringOut = stringWho + " started"; }
example positive(0) fails;

toolA("Drill");
toolA.check();
toolB("");
toolB.check()Failed(stringWhy) { printLine stringWhy; }
toolA.same(toolB)Failed(stringWhy) { printLine stringWhy; }
toolA.same(toolA);
toolA.named("Mill").check();
toolA.named("Mill").same(toolA)Failed(stringWhy) { printLine stringWhy; }
intA = 5;
intABetween();
intABetween(6)Failed(stringWhy) { printLine stringWhy; }
intABetween(1, 4)Failed(stringWhy) { printLine stringWhy; }
intAAbs()Positive();
listIntB(3, 0, 4);
printLine listIntBTotal()Or(-1);
listIntC(3, 4);
listIntCEach(intOne => intOneBetween(1, 5));
listIntCEach(Positive);
listToolAll(toolA, toolB);
listToolAllReady()Failed(stringWhy) { printLine stringWhy; }
stringJob = "job";
jobLong(9);
printLine stringJobStart(jobLong)Or("no");
jobLong.intHours = 2;
printLine stringJobStart(jobLong)Or("no");
