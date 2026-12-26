target csharp, python;

// One-line form: "this" is the value being tested.
stringText;
stringTextRead("Enter a number: ");
stringTextInt(int?Number);
intUserInput;
int?NumberOr(0, intUserInput);

ifIntUserInputOver(10, printLine this);
elseIfIntUserInputOver(5, this = this + 1);
else(printLine this);
printLine intUserInput;

// Block form
ifIntUserInputOver(10) {
    stringSize = "big";
    printLine stringSize;
}
elseIfIntUserInputOver(5) {
    stringSize = "medium";
    printLine stringSize;
}
else {
    stringSize = "small";
    printLine stringSize;
}
