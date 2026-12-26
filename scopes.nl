target csharp, python;

function calculate(listIntPrices, intResult) {
    listIntPricesEach() {
        if(thisOver(10)) {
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
        if(intPriceUnder(intOrder)) {
            intOrder::intTotal(+intPrice);
            intOrder::listIntMatchesAdd(intPrice);
        }
    }
    if(intTotalHasValue()) {
        printLine intTotal;                 // 25, then 55
        if(listIntMatchesHasValue()) {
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
