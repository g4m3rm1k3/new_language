enum mood { Happy, Cross }
model pet { stringName; intAge = 1; doubleWeight = 2; string?Chip; moodNow = mood.Happy; boolTame = true;
    function isOld(boolOut) { boolOut = self.intAgeOver(8); }
    function label(stringOut) { stringOut = self.stringName + "!"; } }
model house { petGuard; listPetAll; listStringRooms; }
model town { listHouseAll; }
function twice(intN, intOut) { intOut = intN * 2; }
function isEven(intN, boolOut) { boolOut = this(%2)Equals(0); }
function below(intN, listIntOut) { loop(1, intN % 3) { listIntOutAdd(this); } }
function fussy(intN, intMax, boolOut) { if(intNOver(100)) { fail "too big"; } boolOut = intNOver(intMax); }
function average(listDoubleA, doubleOut) { doubleOut = listDoubleASum() / listDoubleALength(); }
function big(listIntA, intLow, listIntOut) { listIntAWhere(intV => intVOver(intLow), listIntOut); }
listIntPrices(5, 12, 30, 7, 12);
listIntPricesWhere(Over(10), listIntBig); printLine listIntBig;
printLine listIntPricesWhere(Under(10)); printLine listIntPricesWhere(Equals(12))Length();
printLine listIntPricesWhere(Within(6, 12))Sum(); printLine listIntPricesWhere(IsEven);
printLine listIntPricesWhere(Twice()Over(20)); printLine listIntPricesWhere(intP => intPOver(6) and intPUnder(20));
printLine listIntPricesWhere(intP => intP(%2)Equals(1) or intPEquals(30));
intLow = 11; printLine listIntPricesWhere(Over(intLow))Where(Under(20))Max();
printLine listIntPricesBig(11)Sum();
listIntPricesWhere(Over(10))Each(Twice, listIntDouble); printLine listIntDouble;
listIntPricesWhere(Over(10))Each(printLine);
listIntPricesWhere(Over(10))Each(intP) { intLow(+intP); } printLine intLow;
listIntPricesWhere(Over(10))Each(end, 0, -1, printLine this - 1);
listIntPricesWhere(Over(10), listIntOut => printLine listIntOut);
listIntCopy = listIntPrices; listIntCopyWhere(Over(10), this); printLine listIntCopy;
listIntCopyWhere(Over(12))Each(Twice, this); printLine listIntCopy;
if(listIntPricesEvery(Over(4))) { printLine "every"; }
if(listIntPricesAny(Over(29)) and listIntPricesLength()Over(2)) { printLine "any"; }
printLine listIntPricesEvery(Over(5)); listIntPricesAny(Equals(99), boolFound); printLine boolFound;
listIntNone(); printLine listIntNoneEvery(Over(5)); printLine listIntNoneAny(Over(5)); printLine listIntNoneWhere(Over(5));
printLine if(listIntPricesAny(Equals(7)), "seven")Else("none");
listStringNames("Ann", "Bo", "Cy"); printLine listStringNamesWhere(Length()Over(2)); printLine listStringNamesWhere(Equals("Bo"));
listDoubleSizes(0.5, 2, 3.25); printLine listDoubleSizesWhere(Near(3, 0.3)); printLine listDoubleSizesWhere(Round()Over(1));
listBoolDone(true, false); printLine listBoolDoneEvery(boolD => boolD); printLine listBoolDoneWhere(Equals(false));
petRex("Rex", 9, 30.5); petTom("Tom", 3, 4, "c7", mood.Cross, false); petMia("Mia", 12);
listPetSome(petRex, petTom); listPetOther(petMia); listStringRooms("Kitchen", "Hall"); listStringNone();
houseA(petMia, listPetSome, listStringRooms); houseB(petTom, listPetOther, listStringNone); listHouseBoth(houseA, houseB); townT(listHouseBoth);
listPetSomeEach(this.stringName, printLine); listPetSomeEach(this.intAge, listIntAges); printLine listIntAges; printLine listIntAgesSum();
listPetSomeEach(this.doubleWeight, listDoubleWeights); printLine listDoubleWeightsAverage();
listHouseBothEach(this.listPetAll, listPetEveryone); listPetEveryoneEach(this.stringName, listStringEveryone); printLine listStringEveryone; printLine listPetEveryone;
listHouseBothEach(this.petGuard.stringName, print); printLine;
townT.listHouseAllEach(this.listPetAll, listPetTown); listPetTownEach(this.intAge * 2, listIntTwice); printLine listIntTwice;
listHouseBothEach(this.listStringRooms, listStringRooms); printLine listStringRooms;
listHouseBothEach(this.listPetAllEach(printLine this.stringName));
listHouseBothEach(this.listPetAllEach(label, printLine));
listHouseBothEach(houseOne => houseOne.listPetAll, listPetAgain); printLine listPetAgainLength();
listHouseBothEach(end, 0, -1, this.listPetAll, listPetBack); listPetBackEach(this.stringName, print); printLine;
listHouseBothEach(end, 0, -1, this.listPetAllEach(printLine this.intAge));
listIntPricesEach(this * 2, listIntMore); printLine listIntMore; listIntPricesEach(this + 1, this); printLine listIntPrices;
loop(1, 2) { listIntPricesEach(this, 3, 1, print this); printLine; }
listDoubleSizesEach(this / 2, listDoubleHalf); printLine listDoubleHalf; listIntPricesEach(this / 2, listDoubleHalf2); printLine listDoubleHalf2;
listIntPricesEach(Below, listIntCounted); printLine listIntCounted;
listPetSomeWhere(isOld, listPetOld); listPetOldEach(this.stringName, printLine); printLine listPetSomeWhere(this.moodNowEquals(mood.Cross))Length();
printLine listPetSomeWhere(this.boolTame)Length(); printLine listPetSomeWhere(petOne => petOne.isOld())Length();
printLine listIntPricesWhere(thisOver(6) and thisUnder(20)); printLine listIntPricesWhere(this(%2)Equals(0) or thisOver(30)); printLine listStringNamesWhere(thisLength()Over(2));
if(listPetSomeEvery(this.intAgeOver(2))) { printLine "all over 2"; } if(listPetSomeAny(this.intAgeOver(50))) { printLine "wrong"; }
if(listHouseBothAny(this.listPetAllAny(this.intAgeOver(11)))) { printLine "old one"; }
listHouseBothEach() { printLine this.listPetAllEvery(isOld); }
listHouseBothWhere(this.listPetAllAny(isOld))Each(this.petGuard.stringName, listStringGuards); printLine listStringGuards;
listMoodAll(mood.Happy, mood.Cross); printLine listMoodAllWhere(Equals(mood.Cross));
if(listIntPricesAny(Fussy(1))) { printLine "x"; } printLine listIntPricesWhere(Fussy(1)Or(false));
listIntPricesEach(100 - this, print); printLine; listIntPricesEach(if(thisOver(10), "dear")Else("cheap"), listStringLabels); printLine listStringLabels;
