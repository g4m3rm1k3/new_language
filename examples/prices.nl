target csharp, python;

// Prices are in cents, and division rounds down to a whole cent.
// Multiply before dividing: 15 / 100 on its own would be 0.
function percentOff(intPrice : >= 0 <= 1000000, intPercent : >= 0 <= 100, intResult : >= 0) {
    intResult = intPrice - intPrice * intPercent / 100;
}
example percentOff(2000, 15) = 1700;
example percentOff(999, 10) = 900;       // 99.9 off rounds down to 99
example percentOff(2000, 100) = 0;
example percentOff(2000, 101) fails;

listIntPrices(450, 1200, 300, 2500);
listIntPricesSum(intAverage);
listIntPricesLength(intCount);
intAverage(/intCount);
printLine intAverage;                       // 1112

intAveragePercentOff(15, intSale);
printLine intSale;                          // 946

intSeconds = 200;
intMinutes = intSeconds / 60;
printLine intMinutes;                       // 3
intSeconds(%60);
printLine intSeconds;                       // 20
