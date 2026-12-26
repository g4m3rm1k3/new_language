target csharp, python;

function calculate(listIntPrices, intResult) {
    listIntPricesEach() {
        ifThisOver(10) {
            calculate::intTotalAdd(this);
        }
    }
    intTotalOr(0, intResult);
}

intTotal = 999;
listIntOrders(5, 20, 50);
listIntPrices(10, 15, 30);

listIntOrdersEach(intOrder) {
    intOrderPrint();
    listIntPricesEach(intPrice) {
        ifIntPriceUnder(intOrder) {
            intOrder::intTotalAdd(intPrice);
            intOrder::listIntMatchesAdd(intPrice);
        }
    }
    ifIntTotalHasValue() {
        intTotalPrint();                 // 25, then 55
        ifListIntMatchesHasValue() {
            listIntMatchesPrint();
        }
    }
    else {
        stringNote = "No matches";
        stringNotePrint();               // first order only
    }
}

intTotalPrint();                         // 999, untouched
listIntPricesCalculate(intSum);
intSumPrint();                           // 45
