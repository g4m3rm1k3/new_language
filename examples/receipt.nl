target csharp, python;

// The first value starts the text. Each + adds to the end. Numbers become text.
enum size { Small, Large }

function receiptLine(sizeCup, intCount : > 0, intCents : >= 0, stringResult) {
    stringResult(intCount, +" x ", +sizeCup, +" = ", +(intCount * intCents), +" cents");
}
example receiptLine(size.Large, 2, 450) = "2 x Large = 900 cents";

sizeCup = size.Small;
sizeCupReceiptLine(3, 300, stringLine);
printLine stringLine;                       // 3 x Small = 900 cents

intTotal(900, +450, -100);               // start at 900, then add and subtract
stringLine("Total: ", +intTotal);        // starts fresh
stringLine(+" cents");                   // adds to the end
printLine stringLine;                       // Total: 1250 cents
