enum size { Small, Large }
model part { stringName; double?Weight; }
model holder { partMain; stringCode; }
model order { intToolId; stringNote = 'a "b" \ c'; size?Box; sizeBag = size.Small; boolGift = true; doublePrice = 0.0; listPartAll; mapPartBy; mapDoubleRates; listSizeSizes; }
partA("nut", 0.0000001);
partB("bölt 😀");
orderNew(7);
printLine orderNewToJson();
orderNew.sizeBag = size.Large;
orderNew.doublePrice = 3.0;
orderNew.listPartAllAdd(partA);
orderNew.listPartAllAdd(partB);
orderNew.mapPartBy("a b", partA);
orderNew.mapDoubleRates("x", 2.5);
orderNew.listSizeSizesAdd(size.Large);

orderNewToJson(stringBody);
printLine stringBody;
stringBodyFromJson(orderAgain);
orderAgainToJson(stringAgain);
printLine if(stringAgainEquals(stringBody), "same")Else("different");
listIntAges(1, 2);
printLine listIntAgesToJson();
printLine orderNew.listPartAllToJson();
printLine orderNew.mapPartByToJson()Length();
printLine partBToJson();
stringLines = "one	two";
listStringAll(stringLines);
printLine listStringAllToJson();
function send(listPartAll, stringOut) { listPartAllToJson(stringOut); }
printLine orderNew.listPartAllSend();
holderA(partA, "x"); printLine holderAToJson();
stringA = "a b"; stringASplit(" ", listStringB)ToJson(stringC); printLine stringC; printLine listStringB;
function first(listPartAll, partOut) { listPartAllAt(0, partOut); }
listPartAll(partA);
printLine listPartAllFirst()ToJson();
listPartAllAt(0)ToJson(stringPart);
listPartAllAt(0, partNow)ToJson(stringPartNow);
if(stringPartEquals(stringPartNow)) { printLine partNow; }
listPartAllEach(ToJson, printLine);
listPartAllEach(ToJson, listStringParts);
printLine listStringPartsLength();
