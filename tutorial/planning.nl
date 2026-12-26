// Fictional minutes for the tutorial. No machine commands or cutting parameters.
enum operation { Profile, Pocket, Drill }

interface timing {
    function minutes(operationKind, intParts : > 0 <= 1000, intResult : > 0);
}

// One setup for the job, then a full cycle for each part.
model single implements timing {
    intSetup = 6;

    function minutes(operationKind, intParts : > 0 <= 1000, intResult : > 0) {
        intCycle;
        ifOperationKindEquals(operation.Profile) { intCycle = 4; }
        elseIfOperationKindEquals(operation.Pocket) { intCycle = 7; }
        elseIfOperationKindEquals(operation.Drill) { intCycle = 2; }
        intResult = singleSelf.intSetup + intCycle * intParts;
    }
}

// More setup time, shorter cycles.
model fixture implements timing {
    intSetup = 18;

    function minutes(operationKind, intParts : > 0 <= 1000, intResult : > 0) {
        intCycle;
        ifOperationKindEquals(operation.Profile) { intCycle = 2; }
        elseIfOperationKindEquals(operation.Pocket) { intCycle = 4; }
        elseIfOperationKindEquals(operation.Drill) { intCycle = 1; }
        intResult = fixtureSelf.intSetup + intCycle * intParts;
    }
}

function estimate(intParts : > 0 <= 1000, operationKind, timingPlan, intResult : > 0) {
    timingPlan.Minutes(operationKind, intParts, intResult);
}
