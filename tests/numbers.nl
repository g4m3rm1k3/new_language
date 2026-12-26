// Every rule for double, bool and the number actions. Expected output: numbers.txt
doubleX = 2; doubleX(*1.5); print doubleX; doubleXSqrt(doubleR); print doubleR; print 0.1 + 0.2; print 1e-7; print 1.5e300 * 2; print 123456789012345680000.0;
intS = 3725; intSDivMod(60, intM, intLeft); print intM; print intLeft;
boolDeep = doubleXOver(2) and intSUnder(9); print boolDeep; ifBoolDeep { print "deep"; } else { print "no"; }
ifDoubleXNear(3, 0.001) { print "near"; } doubleXAtLeast(5, doubleX); print doubleX;
listDoubleL(1, 2.5); listDoubleLSum(doubleT); print listDoubleL; print doubleT; doubleTRound(intT); print intT;
print -0.5; print 0.0; print 1e21; print 1.5e-7; print 0.000001234; print 100.25; print 5e-324; print 1.7976931348623157e308; print 5.684341886080802e-14; print 9007199254740993.0;
model spot { doubleX; doubleY = 0.5; boolSeen = false; double?Z; intN = 3;
function apart(spotTwo, doubleOut : >= 0) {
    doubleDx = spotTwo.doubleX - spotSelf.doubleX; doubleDy = spotTwo.doubleY - spotSelf.doubleY;
    doubleSum = doubleDx * doubleDx + doubleDy * doubleDy; doubleSumSqrt(doubleOut); }
}
spotA(1); print spotA; spotA.doubleX(+0.25); spotA.boolSeen = true; print spotA; stringT("x=", +spotA.doubleX, +true); print stringT;
spotB(4, 4.5); spotA.Apart(spotB, doubleGap); print doubleGap;
function half(intA, doubleOut) { doubleOut = intA / 2.0; }
example half(3) = 1.5;
function wide(doubleA : > 0 <= 10.5 ? 1, boolFlag ?? true, doubleOut) { doubleOut = doubleA; ifBoolFlag { doubleOut(*2); } }
example wide(2) = 4; example wide(-1) = 2; example wide(2, false) = 2; example wide(0.1) = 0.2;
doubleY = -7.5; print doubleY % 2; print 7.5 % -2; print doubleY / 2; doubleYRound(intQ); print intQ; doubleYFloor(intQ); print intQ; doubleYCeiling(intQ); print intQ; doubleYAbs(doubleQ); print doubleQ;
stringN = " 12.5e1 "; stringNToDouble(double?P); ifDouble?PHasValue() and double?POver(3) { print double?P; } stringN = "abc"; stringNToDouble(double?P); double?POr(1, doubleQ); print doubleQ;
intV = -7; intVDivMod(2, intV, intW); print intV; print intW; intVAbs(intV); print intV; intVAtMost(3, intV); print intV;
boolA = false; boolB = boolA; ifBoolBEquals(false) and intVOver(1) { print "off"; } boolB = intVEquals(3) or boolA; print boolB; listBoolF(true, boolA); print listBoolF;
boolC = intV(%2)Equals(1); print boolC; listDoubleLFor(doubleI => doubleI / 2, listDoubleM); print listDoubleM; listDoubleLMax(doubleQ); print doubleQ; listDoubleLEach() { ifThisOver(1) { print this; } }
listDoubleLFor(this(*2)); print listDoubleL;
