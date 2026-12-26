target csharp;
using winui;
using planning;

window jobPlanner {
    stringTitle = "NameLang  /  Job planner";
    stringBrand = "NAMELANG    /    CAM LAB";
    stringHeading = "Job time planner";
    stringSubtitle = "Compare two setups for the same batch.";
    stringHint = "Shorter bars mean less time. Both estimates include setup.";
    stringFooter = "Tutorial data only. Times are fictional.";
    intWidth = 760;
    intHeight = 700;

    dropdown operationKind {
        stringLabel = "Operation";
        operationDefault = operation.Pocket;
    }
    numberbox intParts {
        stringLabel = "Parts in batch";
        intDefault = 8;
    }
    button reset {
        stringLabel = "Reset";
        onClick() { reset(); }
    }

    headline stringSummary;
    text stringDetail;
    bar intSingleTime("Single setup", "min");
    bar intFixtureTime("Batch fixture", "min");

    onChange() {
        singleStandard;
        fixtureBatch;
        intPartsEstimate(operationKind, singleStandard, intSingleTime);
        intPartsEstimate(operationKind, fixtureBatch, intFixtureTime);

        intBest = intSingleTime;
        intSaving = intFixtureTime - intSingleTime;
        stringFaster = "Single setup";
        if(intFixtureTimeUnder(intSingleTime)) {
            intBest = intFixtureTime;
            intSaving = intSingleTime - intFixtureTime;
            stringFaster = "Batch fixture";
        }
        intSavingString(stringSaving);
        stringSummary = stringFaster + " saves " + stringSaving + " min";
        if(intSavingEquals(0)) {
            stringSummary = "Both setups take the same time";
        }

        stringUnit = " parts";
        if(intPartsEquals(1)) { stringUnit = " part"; }
        operationKindString(stringKind);
        intPartsString(stringCount);
        intBestString(stringBest);
        stringDetail = stringKind + "  /  " + stringCount + stringUnit + "  /  " + stringBest + " min minimum";
    }
}
