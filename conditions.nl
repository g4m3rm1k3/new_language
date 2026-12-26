target csharp, python;

// One-line form: "this" is the value being tested.
stringText;
stringTextRead("Enter a number: ");
stringTextInt(int?Number);
intUserInput;
int?NumberOr(0, intUserInput);

ifIntUserInputOver(10, thisPrint());
elseIfIntUserInputOver(5, this = this + 1);
else(thisPrint());
intUserInputPrint();

// Block form
ifIntUserInputOver(10) {
    stringSize = "big";
    stringSizePrint();
}
elseIfIntUserInputOver(5) {
    stringSize = "medium";
    stringSizePrint();
}
else {
    stringSize = "small";
    stringSizePrint();
}
