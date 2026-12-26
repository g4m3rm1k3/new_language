target csharp, python;
using planning;

operationKind = operation.Pocket;
intParts = 8;
singleStandard;
fixtureBatch;

printLine operationKind;                                     // Pocket
intPartsEstimate(operationKind, singleStandard, intTime);
printLine intTime;                                           // 62
intPartsEstimate(operationKind, fixtureBatch, intTime);
printLine intTime;                                           // 50
