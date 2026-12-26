// Generated from a .nl file. Edit that instead.
#nullable enable
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;

internal static class NameLangApi
{
    internal static int fn_single_Minutes(M_single singleSelf, M_operation operationKind, int intParts)
    {
        checked
        {
            if (!Enum.IsDefined(typeof(M_operation), operationKind)) throw new ArgumentOutOfRangeException(nameof(operationKind));
            if (intParts <= 0)
            {
                throw new ArgumentException("line 12: contract failed: intParts > 0");
            }
            if (intParts > 1000)
            {
                throw new ArgumentException("line 12: contract failed: intParts <= 1000");
            }
            int intResult = 0;
            int intCycle = 0;
            if (operationKind == M_operation.Profile)
            {
                intCycle = 4;
            }
            else if (operationKind == M_operation.Pocket)
            {
                intCycle = 7;
            }
            else if (operationKind == M_operation.Drill)
            {
                intCycle = 2;
            }
            intResult = (singleSelf.f_intSetup + (intCycle * intParts));
            if (intResult <= 0)
            {
                throw new ArgumentException("line 12: contract failed: intResult > 0");
            }
            return intResult;
        }
    }
    internal static int fn_fixture_Minutes(M_fixture fixtureSelf, M_operation operationKind, int intParts)
    {
        checked
        {
            if (!Enum.IsDefined(typeof(M_operation), operationKind)) throw new ArgumentOutOfRangeException(nameof(operationKind));
            if (intParts <= 0)
            {
                throw new ArgumentException("line 25: contract failed: intParts > 0");
            }
            if (intParts > 1000)
            {
                throw new ArgumentException("line 25: contract failed: intParts <= 1000");
            }
            int intResult = 0;
            int intCycle = 0;
            if (operationKind == M_operation.Profile)
            {
                intCycle = 2;
            }
            else if (operationKind == M_operation.Pocket)
            {
                intCycle = 4;
            }
            else if (operationKind == M_operation.Drill)
            {
                intCycle = 1;
            }
            intResult = (fixtureSelf.f_intSetup + (intCycle * intParts));
            if (intResult <= 0)
            {
                throw new ArgumentException("line 25: contract failed: intResult > 0");
            }
            return intResult;
        }
    }
    internal static int fn_Estimate(int intParts, M_operation operationKind, M_timing timingPlan)
    {
        checked
        {
            if (!Enum.IsDefined(typeof(M_operation), operationKind)) throw new ArgumentOutOfRangeException(nameof(operationKind));
            if (intParts <= 0)
            {
                throw new ArgumentException("line 34: contract failed: intParts > 0");
            }
            if (intParts > 1000)
            {
                throw new ArgumentException("line 34: contract failed: intParts <= 1000");
            }
            int intResult = 0;
            intResult = timingPlan.Minutes(operationKind, intParts);
            if (intResult <= 0)
            {
                throw new ArgumentException("line 34: contract failed: intResult > 0");
            }
            return intResult;
        }
    }
}
enum M_operation { Profile, Pocket, Drill }
interface M_timing
{
    int Minutes(M_operation operationKind, int intParts);
}
record M_single : M_timing
{
    public int f_intSetup { get; set; } = 6;
    public int Minutes(M_operation operationKind, int intParts) => NameLangApi.fn_single_Minutes(this with { }, operationKind, intParts);
    public override string ToString() => "Single(" + "Setup=" + f_intSetup + ")";
}
record M_fixture : M_timing
{
    public int f_intSetup { get; set; } = 18;
    public int Minutes(M_operation operationKind, int intParts) => NameLangApi.fn_fixture_Minutes(this with { }, operationKind, intParts);
    public override string ToString() => "Fixture(" + "Setup=" + f_intSetup + ")";
}

static class Rt
{
    public static List<int> Indexes(int count, (int Start, int End, int Step) r)
    {
        var result = new List<int>();
        if (count == 0) return result;
        long start = r.Start == -1 ? count - 1 : r.Start;
        long end = r.End == -1 ? count - 1 : r.End;
        if (r.Step == 0) throw new Exception("step must not be 0");
        for (long i = start; r.Step > 0 ? i <= end : i >= end; i += r.Step)
        {
            if (i < 0 || i >= count) throw new Exception("range goes outside the list");
            result.Add((int)i);
        }
        return result;
    }
    public static int Divide(int a, int b)
    {
        if (b == 0) throw new DivideByZeroException("cannot divide by 0");
        return checked((int)(((long)a - Remainder(a, b)) / b));
    }
    public static int Remainder(int a, int b)
    {
        if (b == 0) throw new DivideByZeroException("cannot take a remainder by 0");
        long r = (long)a % b;
        return (int)(r != 0 && r < 0 != b < 0 ? r + b : r);
    }
    public static int? ToInt(string text) =>
        System.Text.RegularExpressions.Regex.IsMatch(text.Trim(), @"^[+-]?[0-9]+\z")
        && int.TryParse(text.Trim(), out var n) ? n : null;
    public static string Show<T>(List<T> list) => "[" + string.Join(", ", list) + "]";
    public static int Length(string s) => s.EnumerateRunes().Count();
}
