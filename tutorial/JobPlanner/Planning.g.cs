// Generated from a .nl file. Edit that instead.
#nullable enable
using System;

public static class NameLangApi
{
    public static int fn_single_Minutes(Single self, Operation operationKind, int intParts)
    {
        checked
        {
            if (!Enum.IsDefined(typeof(Operation), operationKind)) throw new ArgumentOutOfRangeException(nameof(operationKind));
            if (intParts <= 0)
            {
                throw new Failure("contract failed: intParts > 0"); // line 12
            }
            if (intParts > 1000)
            {
                throw new Failure("contract failed: intParts <= 1000"); // line 12
            }
            int intResult = 0;
            int intCycle = 0;
            if (operationKind == Operation.Profile)
            {
                intCycle = 4;
            }
            else if (operationKind == Operation.Pocket)
            {
                intCycle = 7;
            }
            else if (operationKind == Operation.Drill)
            {
                intCycle = 2;
            }
            intResult = (self.Setup + (intCycle * intParts));
            if (intResult <= 0)
            {
                throw new Failure("contract failed: intResult > 0"); // line 12
            }
            return intResult;
        }
    }
    public static int fn_fixture_Minutes(Fixture self, Operation operationKind, int intParts)
    {
        checked
        {
            if (!Enum.IsDefined(typeof(Operation), operationKind)) throw new ArgumentOutOfRangeException(nameof(operationKind));
            if (intParts <= 0)
            {
                throw new Failure("contract failed: intParts > 0"); // line 25
            }
            if (intParts > 1000)
            {
                throw new Failure("contract failed: intParts <= 1000"); // line 25
            }
            int intResult = 0;
            int intCycle = 0;
            if (operationKind == Operation.Profile)
            {
                intCycle = 2;
            }
            else if (operationKind == Operation.Pocket)
            {
                intCycle = 4;
            }
            else if (operationKind == Operation.Drill)
            {
                intCycle = 1;
            }
            intResult = (self.Setup + (intCycle * intParts));
            if (intResult <= 0)
            {
                throw new Failure("contract failed: intResult > 0"); // line 25
            }
            return intResult;
        }
    }
    public static int fn_Estimate(int intParts, Operation operationKind, Timing timingPlan)
    {
        checked
        {
            if (!Enum.IsDefined(typeof(Operation), operationKind)) throw new ArgumentOutOfRangeException(nameof(operationKind));
            if (intParts <= 0)
            {
                throw new Failure("contract failed: intParts > 0"); // line 34
            }
            if (intParts > 1000)
            {
                throw new Failure("contract failed: intParts <= 1000"); // line 34
            }
            int intResult = 0;
            intResult = timingPlan.Minutes(operationKind, intParts);
            if (intResult <= 0)
            {
                throw new Failure("contract failed: intResult > 0"); // line 34
            }
            return intResult;
        }
    }
}
public enum Operation { Profile, Pocket, Drill }
public interface Timing
{
    int Minutes(Operation operationKind, int intParts);
}
public record Single : Timing
{
    public int Setup { get; set; } = 6;
    public int Minutes(Operation operationKind, int intParts) => NameLangApi.fn_single_Minutes(Copy(), operationKind, intParts);
    public Single Copy() => this with {  };
    public override string ToString() => "Single(" + "Setup=" + Setup + ")";
}
public record Fixture : Timing
{
    public int Setup { get; set; } = 18;
    public int Minutes(Operation operationKind, int intParts) => NameLangApi.fn_fixture_Minutes(Copy(), operationKind, intParts);
    public Fixture Copy() => this with {  };
    public override string ToString() => "Fixture(" + "Setup=" + Setup + ")";
}

// What a .nl program can handle with Failed or Or.
public class Failure(string why) : ArgumentException(why);
