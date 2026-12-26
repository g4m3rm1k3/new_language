target csharp, python;

// One-line form: "this" is the value being tested.
stringText;
stringTextRead("Enter a number: ");
stringTextInt(int?Number);
intUserInput;
int?NumberOr(0, intUserInput);

ifIntUserInputOver(10, print this);
elseIfIntUserInputOver(5, this = this + 1);
else(print this);
print intUserInput;

// Block form
ifIntUserInputOver(10) {
    stringSize = "big";
    print stringSize;
}
elseIfIntUserInputOver(5) {
    stringSize = "medium";
    print stringSize;
}
else {
    stringSize = "small";
    print stringSize;
}
