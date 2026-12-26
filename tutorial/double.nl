target csharp;
using winui;

window doubleNumber {
    stringTitle = "Double a number";
    intWidth = 520;
    intHeight = 400;

    numberbox intValue {
        stringLabel = "Number";
        intDefault = 21;
    }
    headline stringAnswer;

    button calculate {
        stringLabel = "Calculate";
        onClick() {
            intDoubled = intValue * 2;
            intDoubledString(stringNumber);
            stringAnswer = "Answer = " + stringNumber;
        }
    }
}
