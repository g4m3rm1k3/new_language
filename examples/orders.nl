target csharp, python;

enum status { Open, Paid }

model item { stringName; intCents; }

// Works on any list of items.
function orderTotal(listItemOrder, intResult : >= 0) {
    intResult = 0;
    listItemOrderEach() { intResult(+this.intCents); }
}

// Keep the names of the items that cost more than the limit.
function namesOver(listItemOrder, intLimit, listStringResult) {
    listItemOrderEach(itemLine) {
        if(itemLine.intCentsOver(intLimit)) { listStringResultAdd(itemLine.stringName); }
    }
}

itemBread("Bread", 450);
itemCake("Cake", 1200);
listItemOrder(itemBread, itemCake);

listItemOrderEach(itemLine) {
    stringLine(itemLine.stringName, +": ", +itemLine.intCents);
    printLine stringLine;                   // Bread: 450, then Cake: 1200
}

listItemOrderOrderTotal(intTotal);
printLine intTotal;                         // 1650
listItemOrderNamesOver(1000, listStringBig);
printLine listStringBig;                    // [Cake]

listStringNames("Ann", "Bob");
listStringNamesAdd("Cy");
listStringNamesEach(stringN => stringN + "!", this);
printLine listStringNames;                  // [Ann!, Bob!, Cy!]

listStatusHistory(status.Open, status.Paid);
printLine listStatusHistory;                // [Open, Paid]
