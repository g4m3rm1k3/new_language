// Models, lists and enums inside models. Expected output: nested.txt
enum shape { Line, Arc }
model point { doubleX; doubleY = 0; function gap(pointOther, doubleOut) { doubleD = pointOther.doubleX - pointSelf.doubleX; doubleDAbs(doubleOut); } }
model move { pointFrom; pointTo; shapeKind = shape.Arc; listPointPath; listIntTags; int?Line;
  function reversed(moveOut) { moveOut = moveSelf; moveOut.pointFrom = moveSelf.pointTo; moveOut.pointTo = moveSelf.pointFrom; }
  function size(doubleOut) { moveSelf.pointFrom.Gap(moveSelf.pointTo, doubleOut); } }
model job { moveFirst; stringName = "none"; }
pointA(1, 2); pointB(5); moveM(pointA, pointB); print moveM;
pointA.doubleX = 99; print moveM.pointFrom; moveM.pointFrom.doubleX(+0.5); print moveM.pointFrom.doubleX; print pointA;
moveN = moveM; moveN.pointTo.doubleY = 7; moveN.listPointPathAdd(pointA); moveN.listIntTags(1, 2, 3); print moveM; print moveN;
moveN.Reversed(moveR); print moveR.pointFrom; moveR.Size(doubleL); print doubleL; moveN.pointFrom.Gap(pointB, doubleG); print doubleG;
moveN.listPointPathEach() { print this.doubleX; } moveN.listIntTagsSum(intS); print intS; moveN.listIntTagsFor(this(*2)); print moveN.listIntTags;
jobJ(moveN); jobJ.moveFirst.pointFrom.doubleX = -1; print jobJ.moveFirst.pointFrom; print moveN.pointFrom; jobJ.moveFirst.pointTo(3, 4); print jobJ.moveFirst.pointTo;
ifJobJ.moveFirst.shapeKindEquals(shape.Arc) { print "arc"; } else { print "line"; } jobJ.moveFirst.shapeKind = shape.Line; print jobJ.moveFirst.shapeKind; print moveN.shapeKind;
listMoveAll(moveM, moveN); listMoveAllEach() { print this.pointTo.doubleY; } moveM.pointTo.doubleY = 55; print listMoveAll;
moveN.int?Line = 4; ifMoveN.int?LineHasValue() { print moveN.int?Line; } moveQ; print moveQ; function grow(intA, intB) { intB = intA + 1; } model tag { intN = 1; } tagT; tagT.intNGrow(intO); print intO;
