target csharp, python;

// Prices are in cents. A part of a cent is rounded down, in the customer's favour.
function percentOff(intPrice : >= 0 <= 1000000, intPercent : >= 0 <= 100, intResult : >= 0) {
    intResult = intPrice - intPrice * intPercent / 100 | Floor;
}
example percentOff(2000, 15) = 1700;
example percentOff(999, 10) = 899;       // 899.1 rounds down
example percentOff(2000, 100) = 0;
example percentOff(2000, 101) fails;

listIntPrices(450, 1200, 300, 2500);
listIntPricesSum(intAverage);
listIntPricesLength(intCount);
intAverage = intAverage / intCount | Floor;
printLine intAverage;                       // 1112

intAveragePercentOff(15, intSale);
printLine intSale;                          // 945

intSeconds = 200;
intSecondsDivMod(60, intMinutes, intLeft);
printLine intMinutes;                       // 3
printLine intLeft;                          // 20
