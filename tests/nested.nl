// Models, lists and enums inside models. Expected output: nested.txt
enum shape { Line, Arc }
model point { doubleX; doubleY = 0; function gap(pointOther, doubleOut) { doubleD = pointOther.doubleX - pointSelf.doubleX; doubleDAbs(doubleOut); } }
model move { pointFrom; pointTo; shapeKind = shape.Arc; listPointPath; listIntTags; int?Line;
  function reversed(moveOut) { moveOut = moveSelf; moveOut.pointFrom = moveSelf.pointTo; moveOut.pointTo = moveSelf.pointFrom; }
  function size(doubleOut) { moveSelf.pointFrom.Gap(moveSelf.pointTo, doubleOut); } }
model job { moveFirst; stringName = "none"; }
pointA(1, 2); pointB(5); moveM(pointA, pointB); printLine moveM;
pointA.doubleX = 99; printLine moveM.pointFrom; moveM.pointFrom.doubleX(+0.5); printLine moveM.pointFrom.doubleX; printLine pointA;
moveN = moveM; moveN.pointTo.doubleY = 7; moveN.listPointPathAdd(pointA); moveN.listIntTags(1, 2, 3); printLine moveM; printLine moveN;
moveN.Reversed(moveR); printLine moveR.pointFrom; moveR.Size(doubleL); printLine doubleL; moveN.pointFrom.Gap(pointB, doubleG); printLine doubleG;
moveN.listPointPathEach() { printLine this.doubleX; } moveN.listIntTagsSum(intS); printLine intS; moveN.listIntTagsEach(intT => intT * 2, this); printLine moveN.listIntTags;
jobJ(moveN); jobJ.moveFirst.pointFrom.doubleX = -1; printLine jobJ.moveFirst.pointFrom; printLine moveN.pointFrom; jobJ.moveFirst.pointTo(3, 4); printLine jobJ.moveFirst.pointTo;
if(jobJ.moveFirst.shapeKindEquals(shape.Arc)) { printLine "arc"; } else { printLine "line"; } jobJ.moveFirst.shapeKind = shape.Line; printLine jobJ.moveFirst.shapeKind; printLine moveN.shapeKind;
listMoveAll(moveM, moveN); listMoveAllEach() { printLine this.pointTo.doubleY; } moveM.pointTo.doubleY = 55; printLine listMoveAll;
moveN.int?Line = 4; if(moveN.int?LineHasValue()) { printLine moveN.int?Line; } moveQ; printLine moveQ; function grow(intA, intB) { intB = intA + 1; } model tag { intN = 1; } tagT; tagT.intNGrow(intO); printLine intO;
