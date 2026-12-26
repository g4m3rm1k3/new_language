target csharp, python;
using planning;

operationKind = operation.Pocket;
intParts = 8;
singleStandard;
fixtureBatch;

operationKindPrint();                                     // Pocket
intPartsEstimate(operationKind, singleStandard, intTime);
intTimePrint();                                           // 62
intPartsEstimate(operationKind, fixtureBatch, intTime);
intTimePrint();                                           // 50
