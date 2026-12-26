// Generated from a .nl file. Edit that instead.
#nullable enable
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;

public static class NameLangApi
{
    public static int fn_single_Minutes(Single singleSelf, Operation operationKind, int intParts)
    {
        checked
        {
            if (!Enum.IsDefined(typeof(Operation), operationKind)) throw new ArgumentOutOfRangeException(nameof(operationKind));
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
            intResult = (singleSelf.Setup + (intCycle * intParts));
            if (intResult <= 0)
            {
                throw new ArgumentException("line 12: contract failed: intResult > 0");
            }
            return intResult;
        }
    }
    public static int fn_fixture_Minutes(Fixture fixtureSelf, Operation operationKind, int intParts)
    {
        checked
        {
            if (!Enum.IsDefined(typeof(Operation), operationKind)) throw new ArgumentOutOfRangeException(nameof(operationKind));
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
            intResult = (fixtureSelf.Setup + (intCycle * intParts));
            if (intResult <= 0)
            {
                throw new ArgumentException("line 25: contract failed: intResult > 0");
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

static class Rt
{
    public static List<int> Indexes(int count, (int Start, int End, int Step) r)
    {
        var result = new List<int>();
        if (count == 0) return result;
        long start = r.Start == -1 ? count - 1 : r.Start;
        long end = r.End == -1 ? count - 1 : r.End;
        if (r.Step == 0) throw new Exception("the step cannot be 0");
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
    public static string Show<T>(List<T> list) => "[" + string.Join(", ", list.Select(item => Text(item))) + "]";
    public static double? ToDouble(string text) =>
        System.Text.RegularExpressions.Regex.IsMatch(text.Trim(), @"^[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?\z")
        && double.TryParse(text.Trim(), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out var n)
        && double.IsFinite(n) ? n : null;
    // Doubles are always finite, as ints never wrap around.
    public static double Fin(double x) => double.IsFinite(x) ? x : throw new OverflowException("double overflow");
    public static double Divide(double a, double b) =>
        b == 0 ? throw new DivideByZeroException("cannot divide by 0") : Fin(a / b);
    public static double Remainder(double a, double b)
    {
        if (b == 0) throw new DivideByZeroException("cannot take a remainder by 0");
        double r = a % b;
        return r != 0 && r < 0 != b < 0 ? r + b : r;
    }
    public static double Sqrt(double x) =>
        x < 0 ? throw new ArgumentException("cannot take the square root of a negative number") : Math.Sqrt(x);
    public static int Round(double x) => checked((int)(Math.Floor(x) + (x - Math.Floor(x) >= 0.5 ? 1 : 0)));
    public static string Text(object? value) => value switch
    {
        null => "null", bool b => b ? "true" : "false", double d => Number(d), _ => value.ToString() ?? "",
    };
    // The shortest digits that give back this double, written as JavaScript writes them.
    static string Number(double value)
    {
        if (value == 0) return "0";
        var parts = Math.Abs(value).ToString("R", System.Globalization.CultureInfo.InvariantCulture).Split('E');
        var halves = parts[0].Split('.');
        int point = halves[0].Length + (parts.Length > 1 ? int.Parse(parts[1], System.Globalization.CultureInfo.InvariantCulture) : 0);
        string digits = string.Concat(halves), sign = value < 0 ? "-" : "";
        point -= digits.Length - digits.TrimStart('0').Length;
        digits = digits.Trim('0');
        int size = digits.Length;
        if (size <= point && point <= 21) return sign + digits.PadRight(point, '0');
        if (0 < point && point <= 21) return sign + digits[..point] + "." + digits[point..];
        if (-6 < point && point <= 0) return sign + "0." + new string('0', -point) + digits;
        return sign + digits[0] + (size > 1 ? "." + digits[1..] : "") + "e" + (point > 0 ? "+" : "-") + Math.Abs(point - 1);
    }
    public static int Length(string s) => s.EnumerateRunes().Count();
}
