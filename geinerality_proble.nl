target csharp, python;

// Generality probe: a bakery order system, deliberately not CAM and not the
// tutorial. It exercises enums, interfaces, models, contracts (? / ??),
// nullable parsing, lists, owner scopes, untilMax, globals, destination
// aliasing and interface dispatch in one portable file.
//
// Pressure points to judge (workarounds are marked PRESSURE below):
// money is integer cents and discounts are flat tiers (no float/division),
// there is no list of models, no sorting, no dates, and no portable
// int-to-string conversion, so summaries print in pieces.

enum priority { Standard, Rush, Overnight }

interface delivery {
    function fee(priorityKind, intItems : > 0 <= 500, intResult : >= 0);
}

model counter implements delivery {
    intBase = 0;

    function fee(priorityKind, intItems : > 0 <= 500, intResult : >= 0) {
        intExtra;
        if(priorityKindEquals(priority.Standard)) { intExtra = 0; }
        elseIf(priorityKindEquals(priority.Rush)) { intExtra = 500; }
        elseIf(priorityKindEquals(priority.Overnight)) { intExtra = 1500; }
        intResult = counterSelf.intBase + intExtra;
    }
}

model courier implements delivery {
    intBase = 400;

    function fee(priorityKind, intItems : > 0 <= 500, intResult : >= 0) {
        intExtra;
        if(priorityKindEquals(priority.Standard)) { intExtra = 300; }
        elseIf(priorityKindEquals(priority.Rush)) { intExtra = 700; }
        elseIf(priorityKindEquals(priority.Overnight)) { intExtra = 1200; }
        intResult = courierSelf.intBase + intExtra;
    }
}

model customer {
    stringName;
    intVisits = 1;
    string?Email;

    function visit(customerResult) {
        customerResult = customerSelf;
        customerResult.intVisits(+1);
    }
}

// PRESSURE: a percentage discount needs division, so tiers are flat cents.
function discount(intSubtotal : >= 0, intVisits : >= 0 ? 0 ?? 0, intResult : >= 0 <= intSubtotal) {
    intResult = 0;
    if(intSubtotalOver(9999)) { intResult = 1000; }
    elseIf(intSubtotalOver(4999)) { intResult = 400; }
    elseIf(intSubtotalOver(1999)) { intResult = 150; }
    else {}
    if(intVisitsOver(9)) {
        if(intSubtotalOver(1999)) { intResult(+250); } else {}
    } else {}
}

// Invalid quantity becomes 1, missing quantity defaults to a dozen.
function bulkPrice(intUnitCents : > 0, intQuantity : > 0 <= 100 ? 1 ?? 12, intResult : >= 0) {
    intResult = intUnitCents * intQuantity;
}

function quote(intItems : > 0 <= 500, priorityKind, deliveryPlan, intResult : >= 0) {
    deliveryPlan.Fee(priorityKind, intItems, intResult);
}

function bigItems(listIntPrices, intResult) {
    listIntPricesEach() {
        if(thisOver(1000)) {
            bigItems::intTotal(+this);
        } else {}
    }
    intTotalOr(0, intResult);
}

function pay(intBalance : > 0, intAmount : > 0 <= intBalance, intResult : >= 0) {
    intResult = intBalance - intAmount;
}

globalIntOrders;
intOrders(+1);

customerBuyer("Ann", 12);
customerBuyer.string?Email = "ann@example.com";
customerBuyer.Visit(customerLoyal);
printLine customerBuyer.intVisits;          // 12, original unchanged
printLine customerLoyal.intVisits;          // 13
if(customerBuyer.string?EmailHasValue()) {
    printLine customerBuyer.string?Email;
} else {
    stringNote = "no email";
    printLine stringNote;
}

// PRESSURE: no list of models, so items are bare prices; names would need a
// parallel structure the language cannot express (no list of strings either).
listIntPrices(450, 1200, 300, 2500);
listIntPricesSum(intSubtotal);
printLine intSubtotal;                      // 4450
listIntPricesMax(intPriciest);
printLine intPriciest;                      // 2500
listIntPricesLength(intItems);
printLine intItems;                         // 4
listIntPricesBigItems(intBigTotal);
printLine intBigTotal;                      // 3700

listIntPricesEach(intP => intP * 2, listIntDoubled);
printLine listIntDoubled;                   // [900, 2400, 600, 5000]
listIntPricesEach(intP => intP + 50, this);
listIntPricesSum(intSubtotal);
printLine intSubtotal;                      // 4650

// Owner-scoped totals per threshold, expiring each iteration.
listIntThresholds(500, 1500);
listIntThresholdsEach(intThreshold) {
    listIntPricesEach(intPrice) {
        if(intPriceUnder(intThreshold)) {
            intThreshold::intTotal(+intPrice);
            intThreshold::listIntMatchesAdd(intPrice);
        } else {}
    }
    if(intTotalHasValue()) {
        printLine intTotal;                 // 350, then 2100
        if(listIntMatchesHasValue()) {
            printLine listIntMatches;       // [350], then [500, 1250, 350]
        } else {}
    } else {
        stringNote = "no matches";
        printLine stringNote;
    }
}

// Parsing text that may not be a number.
stringText = "24";
stringTextInt(int?Parsed);
int?ParsedOr(0, intParsedShown);
printLine intParsedShown;                   // 24
stringBad = "many";
stringBadInt(int?Bad);
if(int?BadHasValue()) {
    printLine int?Bad;
} else {
    stringNote = "unparsed";
    printLine stringNote;
}

// Contract defaults: invalid vs missing.
intUnitCents = 200;
intUnitCentsBulkPrice(0, intBulkTotal);
printLine intBulkTotal;                     // 200
intUnitCentsBulkPrice(intBulkTotal);
printLine intBulkTotal;                     // 2400

intSubtotalDiscount(customerBuyer.intVisits, intDiscount);
printLine intDiscount;                      // 400 (150 tier + 250 loyalty)

priorityKind = priority.Rush;
printLine priorityKind;                     // Rush
stringLabel = "standard";
if(priorityKindEquals(priority.Standard)) { stringLabel = "standard"; }
elseIf(priorityKindEquals(priority.Rush)) { stringLabel = "rush"; }
elseIf(priorityKindEquals(priority.Overnight)) { stringLabel = "overnight"; }
printLine stringLabel;                      // rush

counterDesk;
courierRider;
intItemsQuote(priorityKind, counterDesk, intCounterFee);
printLine intCounterFee;                    // 500
intItemsQuote(priorityKind, courierRider, intCourierFee);
printLine intCourierFee;                    // 1100

intTotalDue = intSubtotal - intDiscount + intCourierFee;
printLine intTotalDue;                      // 5350

// Bounded loop: runs until the condition holds, at most 5 passes.
intBatches = 3;
intBatchesEquals(0) untilMax(5) {
    intBatches(-1);
    printLine intBatches;                   // 2, 1, 0
}

// Destination aliasing: pay out of the wallet into itself.
intWallet = 10000;
intWalletPay(intTotalDue, intWallet);
printLine intWallet;                        // 4650

printLine intOrders;                        // 1
stringSummary = customerBuyer.stringName + " paid in cents:";
printLine stringSummary;
printLine intTotalDue;                      // 5350