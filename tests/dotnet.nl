// .NET by its own names. It only runs as C#.
target csharp;
using System;
using System.IO;
using System.Diagnostics;
from System.Text using StringBuilder as Builder;

// answers of every kind
stringText = File.ReadAllText("examples/prices.txt"); printLine stringText.Trim();
listStringLines = File.ReadAllLines("examples/prices.txt"); listStringLinesEach(printLine);
intParts = File.ReadAllLines("examples/prices.txt")Length(); printLine intParts;
boolThere = File.Exists("nothing.txt"); printLine boolThere;
doublePower = Math.Pow(2, 3); printLine doublePower;
netFile = FileInfo("examples/prices.txt"); intSize = netFile.Length; if(intSizeOver(10)) { printLine "over 10"; }
printLine netFile.Name.ToUpper();
printLine Math.Pow(2.0, 0.5)Round();

// tests
if(File.Exists("examples/prices.txt") and netFile.LengthOver(10)) { printLine "big"; }
if(File.Exists("nothing.txt")Equals(false)) { printLine "missing"; }
printLine if(File.Exists("nothing.txt"), "there")Else("not there");

// values going in: letters, lists, choices, any number of values
stringSeven = "7"; printLine stringSeven.PadLeft(3, "0");
printLine String.Join(" + ", listStringLines);
printLine Path.Combine("a", "b", "c").Replace("\", "/");
if(Environment.GetFolderPath(Environment.SpecialFolder.Desktop)Length()Over(-1)) { printLine "folder"; }
printLine String.Concat("a", "b", "c", "d", "e");

// lists
listStringLinesEach(this.Split(",")Length(), printLine);
listStringLinesWhere(this.StartsWith("C"), listStringCakes); printLine listStringCakes;
listStringLinesWhere(File.Exists(this), listStringFiles); printLine listStringFiles;
listStringLinesEach() { netReader = StringReader(this); printLine netReader.ReadLine()Or("empty"); }

// objects
netDay = DateTime(2030, 1, 31); printLine netDay.AddDays(1).Month; printLine netDay.DayOfWeek;
netDay = netDay.AddDays(1); printLine netDay.Day;
netWatch = Stopwatch(); netWatch.Start(); netWatch.Stop(); printLine netWatch.IsRunning;
netLine = Builder(); netLine.Append("abc"); netLine.Length = 2; printLine netLine.ToString();

// nothing, and failures
string?Home = Environment.GetEnvironmentVariable("NL_NOT_SET"); printLine string?HomeOr("no home");
printLine Environment.GetEnvironmentVariable("NL_NOT_SET")Or("still none");
printLine Int32.Parse("x")Or(0) + 1;
stringLost = File.ReadAllText("no/such/file")Failed(stringWhy) { stringLost = "lost"; if(stringWhyLength()Over(0)) { printLine "why"; } }
printLine stringLost;
File.Delete("no/such/folder/file")Failed() { printLine "not deleted"; }
netFound = Directory.GetParent("/")Failed(stringWhy) { printLine stringWhy; netFound = DirectoryInfo("a"); }
printLine netFound.Name;
netFound = Directory.GetParent("b/c"); printLine netFound.Name;

// a Task is waited for
printLine File.ReadAllTextAsync("examples/prices.txt")Length();

// your own functions stay plain, and take what .NET gives
function shout(stringA, stringOut) { stringOut = stringA + "!"; }
printLine File.ReadAllText("examples/prices.txt")Shout();
printLine stringSevenShout();
