// Fictional minutes for the tutorial. No machine commands or cutting parameters.
enum operation { Profile, Pocket, Drill }

interface timing {
    function minutes(operationKind, intParts, intResult);
}

// One setup for the job, then a full cycle for each part.
model single implements timing {
    intSetup = 6;

    function minutes(operationKind, intParts, intResult) {
        intCycle = 4;
        ifOperationKindEquals(operation.Pocket) { intCycle = 7; }
        ifOperationKindEquals(operation.Drill) { intCycle = 2; }
        intResult = singleSelf.intSetup + intCycle * intParts;
    }
}

// More setup time, shorter cycles.
model fixture implements timing {
    intSetup = 18;

    function minutes(operationKind, intParts, intResult) {
        intCycle = 2;
        ifOperationKindEquals(operation.Pocket) { intCycle = 4; }
        ifOperationKindEquals(operation.Drill) { intCycle = 1; }
        intResult = fixtureSelf.intSetup + intCycle * intParts;
    }
}

function estimate(intParts : > 0 <= 1000, operationKind, timingPlan, intResult : > 0) {
    timingPlan.Minutes(operationKind, intParts, intResult);
}
