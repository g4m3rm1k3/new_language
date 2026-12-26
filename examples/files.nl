// Read a price list with .NET. The prices are made up.
target csharp;
using System;
using System.IO;

listStringLines = File.ReadAllLines("prices.txt")Failed(stringWhy) {
    printLine "No price list: " + stringWhy;
    listStringLines();
}

printLine listStringLinesLength();
listStringLinesEach(this.ToUpper(), printLine);

// only the lines that start with C
listStringLinesWhere(this.StartsWith("C"), listStringCakes);
printLine listStringCakes;

netFile = FileInfo("prices.txt");
if(netFile.Exists) { printLine netFile.Name; }
