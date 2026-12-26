target csharp, python;

// An invalid quantity becomes 1. A missing quantity becomes 12.
function bulkPrice(intUnitCents : > 0, intQuantity : > 0 <= 100 ? 1 ?? 12, intResult : >= 0) {
    intResult = intUnitCents * intQuantity;
}
example bulkPrice(200, 3) = 600;
example bulkPrice(200) = 2400;           // missing: a dozen
example bulkPrice(200, 0) = 200;         // invalid: charged for 1
example bulkPrice(200, 101) = 200;       // also charged for 1. Is that what you want?

// You cannot pay more than you have.
function pay(intBalance : > 0, intAmount : > 0 <= intBalance, intResult : >= 0) {
    intResult = intBalance - intAmount;
}
example pay(500, 100) = 400;
example pay(500, 500) = 0;
example pay(100, 500) fails;

intUnitCents = 200;
intUnitCentsBulkPrice(intTotal);
printLine intTotal;                         // 2400
