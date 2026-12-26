target csharp, python;

function calculate(listIntPrices, intResult) {
    listIntPricesEach() {
        ifThisOver(10) {
            calculate::intTotal(+this);
        }
    }
    intTotalOr(0, intResult);
}

intTotal = 999;
listIntOrders(5, 20, 50);
listIntPrices(10, 15, 30);

listIntOrdersEach(intOrder) {
    printLine intOrder;
    listIntPricesEach(intPrice) {
        ifIntPriceUnder(intOrder) {
            intOrder::intTotal(+intPrice);
            intOrder::listIntMatchesAdd(intPrice);
        }
    }
    ifIntTotalHasValue() {
        printLine intTotal;                 // 25, then 55
        ifListIntMatchesHasValue() {
            printLine listIntMatches;
        }
    }
    else {
        stringNote = "No matches";
        printLine stringNote;               // first order only
    }
}

printLine intTotal;                         // 999, untouched
listIntPricesCalculate(intSum);
printLine intSum;                           // 45
