// Every rule for double, bool and the number actions. Expected output: numbers.txt
doubleX = 2; doubleX(*1.5); printLine doubleX; doubleXSqrt(doubleR); printLine doubleR; printLine 0.1 + 0.2; printLine 1e-7; printLine 1.5e300 * 2; printLine 123456789012345680000.0;
intS = 3725; intSDivMod(60, intM, intLeft); printLine intM; printLine intLeft;
boolDeep = doubleXOver(2) and intSUnder(9); printLine boolDeep; if(boolDeep) { printLine "deep"; } else { printLine "no"; }
if(doubleXNear(3, 0.001)) { printLine "near"; } doubleXAtLeast(5, doubleX); printLine doubleX;
listDoubleL(1, 2.5); listDoubleLSum(doubleT); printLine listDoubleL; printLine doubleT; doubleTRound(intT); printLine intT;
printLine -0.5; printLine 0.0; printLine 1e21; printLine 1.5e-7; printLine 0.000001234; printLine 100.25; printLine 5e-324; printLine 1.7976931348623157e308; printLine 5.684341886080802e-14; printLine 9007199254740993.0;
model spot { doubleX; doubleY = 0.5; boolSeen = false; double?Z; intN = 3;
function apart(spotTwo, doubleOut : >= 0) {
    doubleDx = spotTwo.doubleX - spotSelf.doubleX; doubleDy = spotTwo.doubleY - spotSelf.doubleY;
    doubleSum = doubleDx * doubleDx + doubleDy * doubleDy; doubleSumSqrt(doubleOut); }
}
spotA(1); printLine spotA; spotA.doubleX(+0.25); spotA.boolSeen = true; printLine spotA; stringT("x=", +spotA.doubleX, +true); printLine stringT;
spotB(4, 4.5); spotA.Apart(spotB, doubleGap); printLine doubleGap;
function half(intA, doubleOut) { doubleOut = intA / 2.0; }
example half(3) = 1.5;
function wide(doubleA : > 0 <= 10.5 ? 1, boolFlag ?? true, doubleOut) { doubleOut = doubleA; if(boolFlag) { doubleOut(*2); } }
example wide(2) = 4; example wide(-1) = 2; example wide(2, false) = 2; example wide(0.1) = 0.2;
doubleY = -7.5; printLine doubleY % 2; printLine 7.5 % -2; printLine doubleY / 2; doubleYRound(intQ); printLine intQ; doubleYFloor(intQ); printLine intQ; doubleYCeiling(intQ); printLine intQ; doubleYAbs(doubleQ); printLine doubleQ;
stringN = " 12.5e1 "; stringNToDouble(double?P); if(double?PHasValue() and double?POver(3)) { printLine double?P; } stringN = "abc"; stringNToDouble(double?P); double?POr(1, doubleQ); printLine doubleQ;
intV = -7; intVDivMod(2, intV, intW); printLine intV; printLine intW; intVAbs(intV); printLine intV; intVAtMost(3, intV); printLine intV;
boolA = false; boolB = boolA; if(boolBEquals(false) and intVOver(1)) { printLine "off"; } boolB = intVEquals(3) or boolA; printLine boolB; listBoolF(true, boolA); printLine listBoolF;
boolC = intV(%2)Equals(1); printLine boolC; listDoubleLEach(doubleI => doubleI / 2, listDoubleM); printLine listDoubleM; listDoubleLMax(doubleQ); printLine doubleQ; listDoubleLEach() { if(thisOver(1)) { printLine this; } }
listDoubleLEach(doubleN => doubleN * 2, this); printLine listDoubleL;
