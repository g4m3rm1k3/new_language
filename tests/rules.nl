enum kind { Mill, Drill }
model tool {
    stringName;
    intFlutes : > 0 ? fail "A tool needs flutes" <= 12;
    doubleSize = 1 : > 0 ? fail "Too thin";
    int?Life : >= 5;
    kindOf = kind.Drill;
    listIntMarks;
    function worn(toolOut) { toolOut = self; toolOut.intFlutes(-1); }
}
model holder { toolMain; intSlot = 1; }
function grow(intStart, intBy, intOut) { intOut = intStart + intBy; }
function make(intFlutes, toolOut) { toolOut("made", intFlutes); }
toolA("Mill", 2);
printLine toolA;
toolA.intFlutes = 3;
toolA.intFlutes(-5)Failed(stringWhy) { printLine stringWhy; }
printLine toolA.intFlutes;
toolA.intFlutes(+20)Failed(stringWhy) { printLine stringWhy; }
toolA.doubleSize = 0.0 Failed(stringWhy) { printLine stringWhy; }
toolA.int?Life = 2 Failed(stringWhy) { printLine stringWhy; }
toolA.int?Life = 9;
toolA.intFlutesGrow(-9, this)Failed(stringWhy) { printLine stringWhy; }
intN = 4;
intNGrow(-9, toolA.intFlutes)Failed(stringWhy) { printLine stringWhy; }
intNMake(toolB);
printLine toolB;
intZero = 0;
intZeroMake(toolB)Failed(stringWhy) { printLine stringWhy; }
printLine toolB.intFlutes;
toolC("bad", intZero)Failed(stringWhy) { printLine stringWhy; toolC("ok", 1); }
printLine toolC;
toolC.worn(toolD)Failed(stringWhy) { printLine stringWhy; toolD = toolC; }
printLine toolD;
holderH(toolA);
holderH.toolMain.intFlutes = 13 Failed(stringWhy) { printLine stringWhy; }
printLine holderH;
listStringJson('{"main":{"name":"a","flutes":2}}', '{"main":{"name":"a","flutes":0}}', '{"main":{"name":"a","flutes":13}}', '{"main":{"name":"a","flutes":3,"life":null,"size":-1}}', '{"main":{"name":"a","flutes":3,"life":1}}', '{"main":{"name":"a"}}', '{"main":{"flutes":0,"name":5}}', '{"main":{"name":"b","flutes":3,"life":7,"size":2,"marks":[1]},"slot":4}');
listStringJsonEach(stringOne) {
    holderNew = holderH;
    stringOneFromJson(holderNew)Failed(stringWhy) { printLine stringWhy; }
    printLine holderNew;
}
listToolAll;
stringList = '[{"name":"a","flutes":2},{"name":"b","flutes":0}]';
stringListFromJson(listToolAll)Failed(stringWhy) { printLine stringWhy; }
listToolAllAdd(toolA);
printLine listToolAllLength();
