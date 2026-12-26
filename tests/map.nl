// Values found by a text.
enum size { Small, Large }
model pet { stringName; intAge = 1; }
model shop { stringName; mapIntStock; mapPetOwned; }
function count(listStringWords, mapIntOut) { listStringWordsEach(stringWord) { mapIntOut(stringWord, mapIntOutAt(stringWord)Or(0) + 1); } }
function price(mapDoublePrices, stringWhat ?? "tea", doubleOut) { mapDoublePricesAt(stringWhat, doubleOut); }
function grow(mapPetAll, mapPetOut) { mapPetAllEach(stringWho, petOne) { petOne.intAge(+1); mapPetOut(stringWho, petOne); } }
function readStock(stringRaw, mapIntOut) { stringRawFromJson(mapIntOut); }

mapDoubleWords("X", 5, "Y", 2.5);
printLine mapDoubleWords;
mapDoubleWords("F", 600);
mapDoubleWords("X", 7);                     // the place stays, the value changes
printLine mapDoubleWords;
printLine mapDoubleWordsAt("X") + mapDoubleWordsAt("Y");
printLine mapDoubleWordsLength();
if(mapDoubleWordsHas("F")) { printLine "a feed"; }
if(mapDoubleWordsHas("f")) { printLine "wrong"; } else { printLine "case counts"; }
printLine mapDoubleWordsHas("Z");
mapDoubleWordsHas("S", boolSpeed); printLine boolSpeed;
if(mapDoubleWordsHas("S") or mapDoubleWordsAt("X")Over(6)) { printLine "either"; }

// a name that isn't there
printLine mapDoubleWordsAt("I")Or(0);
doubleElse = 9;
printLine mapDoubleWordsAt("I")Or(doubleElse);
doubleRadius = 1;
mapDoubleWordsAt("R", doubleRadius)Failed(stringWhy) { printLine stringWhy; }
printLine doubleRadius;
mapDoubleWordsAt("Y", doubleRadius)Failed(stringWhy) { printLine stringWhy; }
printLine doubleRadius;
printLine mapDoubleWordsPrice("F") + mapDoubleWordsPrice()Or(1);

// every one, in the order they came
mapDoubleWordsEach(stringLetter, doubleValue) { print stringLetter + " "; printLine doubleValue; doubleValue(+1); }
mapDoubleWordsKeys()Each(printLine this + "!");
mapDoubleWordsKeys(listStringLetters); printLine listStringLetters;
mapDoubleWordsValues(listDoubleValues); printLine listDoubleValuesSum();
mapDoubleWordsKeys(listStringFound)Where(Equals("Y"), listStringOnly); printLine listStringFoundLength() + listStringOnlyLength();
mapDoubleWordsRemove("X"); mapDoubleWordsRemove("nothing"); mapDoubleWords("A", 1); mapDoubleWords("X", 2);
printLine mapDoubleWords;
mapDoubleWordsEach(stringLetter, doubleValue) { if(doubleValueUnder(3)) { mapDoubleWordsRemove(stringLetter); } }
printLine mapDoubleWords;

// counting, and starting over
stringText = "to be or not to be";
stringTextSplit(" ", listStringAll)Count(mapIntWords)Values(listIntTimes);
printLine mapIntWords; printLine listIntTimesMax();
mapIntWords(); printLine mapIntWords; printLine mapIntWordsLength();
mapIntLater(); loop(1, 3, intRow) { stringKey("n", +intRow); mapIntLater(stringKey, intRow * 10); }
printLine mapIntLater;

// other kinds of values
mapStringHomes("Ann", "Rome"); mapBoolOpen("Mon", true, "Sun", false); mapSizeShirts("Ann", size.Large);
printLine mapStringHomes; printLine mapBoolOpen; printLine mapSizeShirtsAt("Ann");
if(mapBoolOpenAt("Mon")) { printLine "open"; }
petRex("Rex", 3); mapPetAll("a", petRex); petRex.intAge(+10);
mapPetAllAt("a", petCopy); petCopy.intAge(+5);
printLine mapPetAll; printLine petCopy;
mapPetAllGrow(mapPetOlder); printLine mapPetOlder; printLine mapPetAll;
mapPetSame = mapPetAll; mapPetSame("b", petRex); printLine mapPetSameLength() - mapPetAllLength();

// in a model
shopNew("Corner"); shopNew.mapIntStock("tea", 4, "milk", 2);
shopOther = shopNew; shopOther.mapIntStock("tea", 0);
printLine shopNew; printLine shopNew.mapIntStockAt("milk"); printLine shopOther.mapIntStockAt("tea");
shopNew.mapIntStockEach(stringWhat, intLeft) { print stringWhat + " "; print intLeft; }
printLine;

// from JSON
stringStock = '{"tea": 4, "Tea": 5}'; stringStockReadStock(mapIntStock); printLine mapIntStock;
stringShop = '{"name": "x", "stock": {"a b": 1}, "owned": {"r": {"name": "Rex"}}}'; stringShopFromJson(shopRead); printLine shopRead;
listStringBad('{"a": 1, "a": 2}', '{"a": "b"}', "[1]", "{}");
listStringBadEach(stringBad) { stringBadFromJson(mapIntStock)Failed(stringWhy) { printLine stringWhy; } }
printLine mapIntStock;
stringBad = '{"name": "x", "owned": {"r": {"age": 1}}}'; stringBadFromJson(shopRead)Failed(stringWhy) { printLine stringWhy; }
