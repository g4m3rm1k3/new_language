target csharp, python;
using planning;

operationKind = operation.Pocket;
intParts = 8;
singleStandard;
fixtureBatch;

print operationKind;                                     // Pocket
intPartsEstimate(operationKind, singleStandard, intTime);
print intTime;                                           // 62
intPartsEstimate(operationKind, fixtureBatch, intTime);
print intTime;                                           // 50
