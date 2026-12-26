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
    print intOrder;
    listIntPricesEach(intPrice) {
        ifIntPriceUnder(intOrder) {
            intOrder::intTotal(+intPrice);
            intOrder::listIntMatchesAdd(intPrice);
        }
    }
    ifIntTotalHasValue() {
        print intTotal;                 // 25, then 55
        ifListIntMatchesHasValue() {
            print listIntMatches;
        }
    }
    else {
        stringNote = "No matches";
        print stringNote;               // first order only
    }
}

print intTotal;                         // 999, untouched
listIntPricesCalculate(intSum);
print intSum;                           // 45
