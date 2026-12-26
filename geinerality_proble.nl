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
        ifPriorityKindEquals(priority.Standard) { intExtra = 0; }
        elseIfPriorityKindEquals(priority.Rush) { intExtra = 500; }
        elseIfPriorityKindEquals(priority.Overnight) { intExtra = 1500; }
        intResult = counterSelf.intBase + intExtra;
    }
}

model courier implements delivery {
    intBase = 400;

    function fee(priorityKind, intItems : > 0 <= 500, intResult : >= 0) {
        intExtra;
        ifPriorityKindEquals(priority.Standard) { intExtra = 300; }
        elseIfPriorityKindEquals(priority.Rush) { intExtra = 700; }
        elseIfPriorityKindEquals(priority.Overnight) { intExtra = 1200; }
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
    ifIntSubtotalOver(9999) { intResult = 1000; }
    elseIfIntSubtotalOver(4999) { intResult = 400; }
    elseIfIntSubtotalOver(1999) { intResult = 150; }
    else {}
    ifIntVisitsOver(9) {
        ifIntSubtotalOver(1999) { intResult(+250); } else {}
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
        ifThisOver(1000) {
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
customerBuyer.intVisitsPrint();          // 12, original unchanged
customerLoyal.intVisitsPrint();          // 13
ifCustomerBuyer.string?EmailHasValue() {
    customerBuyer.string?EmailPrint();
} else {
    stringNote = "no email";
    stringNotePrint();
}

// PRESSURE: no list of models, so items are bare prices; names would need a
// parallel structure the language cannot express (no list of strings either).
listIntPrices(450, 1200, 300, 2500);
listIntPricesSum(intSubtotal);
intSubtotalPrint();                      // 4450
listIntPricesMax(intPriciest);
intPriciestPrint();                      // 2500
listIntPricesLength(intItems);
intItemsPrint();                         // 4
listIntPricesBigItems(intBigTotal);
intBigTotalPrint();                      // 3700

listIntPricesFor(intP => intP * 2, listIntDoubled);
listIntDoubledPrint();                   // [900, 2400, 600, 5000]
listIntPricesForUpdate(intP => intP + 50);
listIntPricesSum(intSubtotal);
intSubtotalPrint();                      // 4650

// Owner-scoped totals per threshold, expiring each iteration.
listIntThresholds(500, 1500);
listIntThresholdsEach(intThreshold) {
    listIntPricesEach(intPrice) {
        ifIntPriceUnder(intThreshold) {
            intThreshold::intTotal(+intPrice);
            intThreshold::listIntMatchesAdd(intPrice);
        } else {}
    }
    ifIntTotalHasValue() {
        intTotalPrint();                 // 350, then 2100
        ifListIntMatchesHasValue() {
            listIntMatchesPrint();       // [350], then [500, 1250, 350]
        } else {}
    } else {
        stringNote = "no matches";
        stringNotePrint();
    }
}

// Parsing text that may not be a number.
stringText = "24";
stringTextInt(int?Parsed);
int?ParsedOr(0, intParsedShown);
intParsedShownPrint();                   // 24
stringBad = "many";
stringBadInt(int?Bad);
ifInt?BadHasValue() {
    int?BadPrint();
} else {
    stringNote = "unparsed";
    stringNotePrint();
}

// Contract defaults: invalid vs missing.
intUnitCents = 200;
intUnitCentsBulkPrice(0, intBulkTotal);
intBulkTotalPrint();                     // 200
intUnitCentsBulkPrice(intBulkTotal);
intBulkTotalPrint();                     // 2400

intSubtotalDiscount(customerBuyer.intVisits, intDiscount);
intDiscountPrint();                      // 400 (150 tier + 250 loyalty)

priorityKind = priority.Rush;
priorityKindPrint();                     // Rush
stringLabel = "standard";
ifPriorityKindEquals(priority.Standard) { stringLabel = "standard"; }
elseIfPriorityKindEquals(priority.Rush) { stringLabel = "rush"; }
elseIfPriorityKindEquals(priority.Overnight) { stringLabel = "overnight"; }
stringLabelPrint();                      // rush

counterDesk;
courierRider;
intItemsQuote(priorityKind, counterDesk, intCounterFee);
intCounterFeePrint();                    // 500
intItemsQuote(priorityKind, courierRider, intCourierFee);
intCourierFeePrint();                    // 1100

intTotalDue = intSubtotal - intDiscount + intCourierFee;
intTotalDuePrint();                      // 5350

// Bounded loop: runs until the condition holds, at most 5 passes.
intBatches = 3;
intBatchesEquals(0) untilMax(5) {
    intBatches(-1);
    intBatchesPrint();                   // 2, 1, 0
}

// Destination aliasing: pay out of the wallet into itself.
intWallet = 10000;
intWalletPay(intTotalDue, intWallet);
intWalletPrint();                        // 4650

intOrdersPrint();                        // 1
stringSummary = customerBuyer.stringName + " paid in cents:";
stringSummaryPrint();
intTotalDuePrint();                      // 5350