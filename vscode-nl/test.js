"use strict";
// Checks autocomplete and underlines: node vscode-nl/test.js
// Each place is a line with | where the cursor is, and ¦ for a | in the program. The first offers must be the ones
// listed, and every offer must give a program the compiler accepts.
const { spawnSync } = require("child_process");
const fs = require("fs");
const path = require("path");
const { suggest, ACTIONS } = require("./completion");

const root = path.join(__dirname, "..");
const START = `function withdraw(intBalance, intAmount, intResult) { intResult = intBalance - intAmount; }
function shout(stringText, stringOut) { stringOut = stringText + "!"; }
function isAdult(intYears, boolOut) { boolOut = intYearsOver(17); }
enum size { Small, Large }
model pet { stringName; intAge = 1; sizeCoat = size.Small; function older(intYears, petOut) { petOut = self; petOut.intAge(+intYears); } }
listStringNames("Ann", "Bob");
stringFriend = "Eve";
listIntPrices(5, 12);
intWallet = 100;
doubleLength = 2.5;
sizeShirt = size.Small;
petRex("Rex");
int?Age;
boolMember = true;
`;
const all = `printLine stringFriend; printLine listStringNames; printLine listIntPrices; printLine intWallet; printLine doubleLength;
printLine sizeShirt; printLine petRex; printLine int?AgeOr(0); printLine boolMember;`;

const PAY = `function pay(intHave, intAmount : > 0, intLeft) { if(intAmountOver(intHave)) { fail "no"; } intLeft = intHave - intAmount; } `;
const CHECK = `function check(intOne, null) { if(intOneOver(900)) { fail "big"; } } model cup { intSize; function check(null) { if(self.intSizeOver(3)) { fail "big"; } } } `;
const TOOL = `model tool { stringName; intFlutes : > 0 ? fail "No flutes"; intSlot = 1; } `;
const SHOP = `
database shop {
  CREATE TABLE IF NOT EXISTS tools (name TEXT); // it's } here
  function add(stringName, intChanged) { INSERT INTO tools VALUES (:stringName), ('}'); }
  function count(intCount) { SELECT COUNT(*) FROM tools; }
  private function wipe(intChanged) { DELETE FROM tools; }
}
shopMain(":memory:"); printLine shopMain; `;
const IN_ROWS = "database shop {\nCREATE TABLE IF NOT EXISTS tools (id INTEGER PRIMARY KEY, name TEXT NOT NULL, size REAL);\nfunction f(intB, intC) { ";
const ROWS = `
database shop {
  CREATE TABLE IF NOT EXISTS tools (id INTEGER PRIMARY KEY, name TEXT NOT NULL, size REAL);
  function first(toolOut) { SELECT * FROM tools LIMIT 1; }
  function all(listToolAll) { SELECT name, size, id FROM tools; }
  function sums(sizesOut) { SELECT COUNT(*) AS intTotal, MAX(size) AS double?Biggest FROM tools; }
}
shopMain(":memory:"); printLine shopMain; `;
const MAYBE = `function half(intN, int?Out) { if(intNOver(5)) { int?Out = intN; } } function least(intN, int?Low, intOut) { return int?LowOr(1); } `;
// [the line, the first offers, labels that must not be there]
const PLACES = [
  ["Names|", ["listStringNames", "listStringNamesEach", "listStringNamesEach { }"], ["listStringNamesSum", "stringNames"]],
  ["nam|", ["listStringNames"]],
  ["listStr|", ["listStringNames"]],
  ["Prices|", ["listIntPrices"]],
  ["NamesE|", ["listStringNamesEach"]],
  ["Wallet|", ["intWallet", "intWalletWithdraw"], ["intWalletOver", "intWalletSqrt"]],
  ["Rex|", ["petRex"]],
  ["Scores|", ["listStringScores", "listIntScores"]],
  ["Total|", ["stringTotal", "intTotal"]],
  ["Withdraw|", ["stringWithdraw"]],
  ["printLine Wal|;", ["intWallet", "intWalletWithdraw"], ["intWalletOver", "intWalletDivMod"]],
  ["printLine Prices|;", ["listIntPrices", "listIntPricesLength", "listIntPricesSum"]],
  ["printLine Length|;", ["doubleLength"]],
  ["printLine Age|;", ["int?Age", "int?AgeOr"], ["int?AgeAbs"]],
  ["printLine Coat|;", ["petRex.sizeCoat"]],
  ["printLine petRex.|;", ["stringName", "intAge"]],
  ["printLine petRex.Na|;", ["stringName"], ["intAge"]],
  ["printLine petRex.old|;", ["older"]],
  ["petRex.old|", ["older"]],
  ["printLine petRex.older(1)|;", [".older"], ["Older"]],
  ["printLine petRex.older(1).|;", ["older"], ["Older"]],
  ["listPetAll(petRex); listPetAllEach(old|);", ["older"]],
  ["printLine intWalletWithdraw(1)|;", ["Withdraw"], ["Over"]],
  ["if(Wallet|) { printLine 1; }", ["intWallet", "intWalletWithdraw", "intWalletIsAdult"]],
  ["if(intWalletO|) { printLine 1; }", ["intWalletOver"]],
  ["if(intWalletWi|) { printLine 1; }", ["intWalletWithdraw", "intWalletWithin"]],
  ["if(int?Age|) { printLine 1; }", ["int?Age", "int?AgeHasValue"]],
  ["if(Rex|) { printLine 1; }", ["petRex"]],
  ["if(length|) { printLine 1; }", ["doubleLength"], ["doubleLengthEquals"]],
  ["if(Memb|) { printLine 1; }", ["boolMember"]],
  ["if(intWalletWithdraw(1)|) { printLine 1; }", ["Withdraw", "IsAdult", "Over"]],
  ["if(intWallet(%2)|) { printLine 1; }", ["Equals", "Not", "Over", "Under"], ["Withdraw"]],
  ["if(Shirt|) { printLine 1; } else { printLine 2; }", ["sizeShirt", "sizeShirtEquals(size.Small)", "sizeShirtEquals(size.Large)", "sizeShirtEquals"]],
  ["if(sizeShirtL|) { printLine 1; } else { printLine 2; }", ["sizeShirtEquals(size.Large)"], ["sizeShirtEquals(size.Small)"]],
  ["Shirt|", ["sizeShirt", "sizeShirt: if for every choice"]],
  ["if(sizeShirtEquals(|)) { printLine 1; } else { printLine 2; }", ["size.Small", "size.Large"], ["intWallet"]],
  ["sizeShirt = La|;", ["size.Large"]],
  ["listStringNamesEach(|);", ["printLine", "print", "stringName => ..."]],
  ["listStringNamesEach(Sh|);", ["Shout"]],
  ["listIntPricesEach(|);", ["printLine", "print", "intPrice => ..."]],
  ["listStringNamesEach() { printLine thi|; }", ["this", "thisShout", "thisLength"]],
  ["loop(1, 3) { printLine this|; }", ["this", "thisWithdraw"], ["thisLength"]],
  ["listStringNamesEach(stringOne) { printLine One|; }", ["stringOne", "stringOneShout"]],
  ["listStringNamesEach(stringOne => printLine One|);", ["stringOne"]],
  ["listStringNamesEach(stringOne) { printLine stringOne; } printLine One|;", [], ["stringOne"]],
  ["intWalletWithdraw(3, Left|);", ["intLeft"], ["stringLeft"]],
  ["listStringNamesEach(Length, Sizes|);", ["listIntSizes"], ["intSizes", "listStringSizes"]],
  ["printLine if(intWalletOver(3), 1)|;", ["ElseIf", "Else"]],
  ["pri|", ["printLine", "print"]],
  ["model cat { intAge; function f(intOut) { intOut = 2 * self.|; } }", ["intAge"]],
  ["model cat { intAge; function f(catOut) { catOut = sel|; } }", ["self"], ["catSelf"]],
  ["printLine intWallet / 2 ¦|;", ["Round", "Floor", "Ceiling"], ["Length", "Withdraw"]],
  ["printLine intWallet / 2 ¦ Ro|;", ["Round"], ["Floor"]],
  ["printLine intWallet / 2 ¦ Round ¦ |;", ["AtLeast", "AtMost", "Abs", "Withdraw"], ["Round", "Length"]],
  ["printLine \"a\" + stringFriend ¦ |;", ["Length", "Split", "Trim"]],
  ["printLine \"a\" + stringFriend ¦ Shout ¦ |;", ["Length", "Split", "Trim"]],
  ["mapIntAges(\"Ann\", 30); printLine mapIntAges; printLine Ages|;", ["mapIntAges", "mapIntAgesLength", "mapIntAgesAt"], ["mapIntAgesSum", "mapIntAgesEquals"]],
  ["mapIntAges(\"Ann\", 30); printLine mapIntAges; mapIntAgesE|", ["mapIntAgesEach { }"], ["mapIntAgesEach"]],
  ["mapIntAges(\"Ann\", 30); printLine mapIntAges; mapIntAgesR|", ["mapIntAgesRemove"], []],
  ["mapIntAges(\"Ann\", 30); printLine mapIntAges; intAnn = 0; mapIntAgesAt(\"Ann\", intAnn)|\nprintLine intAnn;", ["Failed"], []],
  ["mapIntAges(\"Ann\", 30); printLine mapIntAges; printLine mapIntAgesAt(\"Ann\")|;", ["Or"], []],
  ["mapIntAges(\"Ann\", 30); printLine mapIntAges; if(AgesH|) { printLine 1; }", ["mapIntAgesHas"], []],
  ["mapIntAges(\"Ann\", 30); printLine mapIntAges; mapIntAgesEach(stringWho, intYears) { printLine Who|; }", ["stringWho"], []],
  ["mapIntAges(\"Ann\", 30); printLine mapIntAges; mapIntAgesEach(stringWho, intYears) { printLine 1; } printLine Who|;", [], ["stringWho"]],
  ["mapIntAges(\"Ann\", 30); printLine mapIntAges; mapIntAgesKeys()|", ["Each", "Each { }", "Length", "Split"], []],
  ["function f(mapIntAges, intOut) { mapIntAgesAt(\"x\", intOut); } mapIntAges(\"Ann\", 30); printLine mapIntAges; mapIntAgesF(intGot)|", ["Failed"]],
  ["stringFriendSp|", ["stringFriendSplit"]],
  ["if(WalletNo|) { printLine 1; }", ["intWalletNot"]],
  ["if(Memb|) { printLine 1; }", ["boolMember"], ["boolMemberNot"]],
  ["if(sizeShirtNot(|)) { printLine 1; }", ["size.Small", "size.Large"], ["intWallet"]],
  ["printLine doubleLengthRound(2)|;", ["AtLeast", "AtMost", "Abs", "Round"], ["Or", "Withdraw"]],
  ["stringFriendTr|", ["stringFriendTrim"]],
  ["printLine stringFriendBefore(\";\")|;", ["Or"]],
  ["stringFriendBefore(\";\", this)|", ["Failed"]],
  ["printLine stringFriendTrim()|;", ["Shout"], ["Or", "Failed"]],
  ["if(stringFriendSta|) { printLine 1; }", ["stringFriendStartsWith"]],
  ["printLine intWalletTr|;", [], ["intWalletTrim"]],
  ["printLine listStringNamesWhere(St|);", ["StartsWith"]],
  ["listStringNamesSpl|", ["listStringNamesSplit"]],
  ["Prices|", ["listIntPrices"], ["listIntPricesSplit"]],
  ["stringFriendSplit(newLine, listStringRows)|\nprintLine listStringRows;", ["Each", "Each { }", "Add", "Length", "Split"], ["Failed", "Or"]],
  ["stringFriendSplit(newLine, listStringRows)Spl|; printLine listStringRows;", ["Split"]],
  ["stringFriendSplit(newLine, listStringRows)Split(, listStringLetters); printLine Rows|;", ["listStringRows"]],
  ["intWalletWithdraw(1, intLeft)|", ["Withdraw"], ["Failed", "Or"]],
  ["petRex.older(1, petOld)|", [".older"]],
  ["petRex.older(1, petOld).older(1, petOlder); printLine petOl|;", ["petOlder", "petOld"]],
  ["intHalf = intWallet * 2 / 3 ¦ F|; printLine intHalf;", ["Floor"]],
  ["function half(intPart, intOut) { intOut = 1; } Part|", ["stringPart"], ["intPart"]],
  ["function half(intPart, intOut) {\nexample half(1) = 1;\nPart|", ["stringPart"], ["intPart"]],
  ["intNew = |; printLine intNew;", ["intWallet"], ["intNew", "sizeShirt", "stringFriend", "listIntPrices"]],
  ["intNew = Shirt|;", [], ["sizeShirt"]],
  ["doubleNew = |; printLine doubleNew;", ["doubleLength", "intWallet"], ["sizeShirt"]],
  ["sizeNew = |; printLine sizeNew;", ["size.Small", "size.Large", "sizeShirt"], ["intWallet", "sizeNew"]],
  ["sizeShirt = |;", ["size.Small", "size.Large", "sizeShirt"], ["intWallet"]],
  ["// Nam|", []],
  ['printLine "Nam|";', []],
  ['printLine "a"; printLine Nam|;', ["listStringNames"]],
  ["function half(intPart, intOut) { intOut = Par|; }", ["intPart"], ["intPartWithdraw"]],
  ["function half(intPart, intOut) { intOut = 2 * Par|; }", ["intPart", "intPartWithdraw"], ["intPartHalf"]],
  ["function half(intPart, intOut) { intOut = Wall|; }", [], ["intWallet"]],
  ["function half(Parts|", ["listStringParts"]],
  ["model cat { Name|", ["stringName"]],
  [PAY + "intWalletPay(1, this)|", ["Failed"], ["Or"]],
  [PAY + "intWalletPay(1)Withdraw(1, this)F|", ["Failed"]],
  [PAY + "function tip(intHave, intOut) { intHavePay(1, intOut); } intWalletTip(this)|", ["Failed"]],
  [PAY + "function tip(intHave, intOut) { intOut = intHavePay(1)Or(0) + 1; } intWalletTip(this)|", []],
  [PAY + "printLine intWalletPay(1)|;", ["Or", "Withdraw"], ["Failed"]],
  [PAY + "printLine intWalletPay(1)Or(2)|;", ["Withdraw"], ["Failed", "Or"]],
  [PAY + "intWalletPay(1, this)Failed(stringWhy) { printLine Why|; }", ["stringWhy"]],
  [PAY + "intWalletPay(1, this)Failed(stringWhy) { printLine 1; } printLine Why|;", [], ["stringWhy"]],
  ["intWalletWithdraw(1)AtMost(9, intLow); printLine Low|;", ["intLow"]],
  ["intWalletWithdraw(1, this)|", []],
  ["intWalletWithdraw(1)|", ["Withdraw"], ["Failed"]],
  ["function half(intPart, intOut) { fa|", ["fail"]],
  ["stringFriendFromJson(petRex)|", ["Failed"]],
  ["stringFriendFromJ|", ["stringFriendFromJson"]],
  ["printLine petRexToJ|;", ["petRexToJson"]],
  ["petRexToJ|", ["petRexToJson"]],
  ["printLine listStringNamesToJ|;", ["listStringNamesToJson"]],
  ["printLine sizeShirtToJ|;", [], ["sizeShirtToJson"]],
  ["printLine stringFriendToJ|;", [], ["stringFriendToJson"]],
  ["printLine listStringNamesToJson()|;", ["Shout", "Length"], ["Failed", "Or"]],
  ["printLine stringFriendFromJ|;", [], ["stringFriendFromJson"]],
  ["stringFriendFromJson(New|);", ["petNew"], ["intNew", "sizeNew"]],
  ["function take(stringRaw, petOut) { stringRawFromJson(petOut); } stringFriendTake(this)|", ["Failed"]],
  ["printLine 'a \" Nam|';", []],
  ["fai|", [], ["fail"]],
  [SHOP + "stringName = \"x\"; intChanged = 0; printLine intChanged; shopMain.a|;", ["add"]],
  [SHOP + "intDone = 0; printLine intDone; shopMain.add(\"x\", intDone)|", ["Failed"], ["Or"]],
  [SHOP + "printLine shopMain.count()|;", ["Or"], ["Failed"]],
  [SHOP + "shopMainT|", ["shopMainTogether { }"]],
  [SHOP + "printLine shopMain.w|;", [], ["wipe"]],
  ["database shop {\nCREATE TABLE IF NOT EXISTS tools (name TEXT);\nprivate function wipe(intChanged) { DELETE FROM tools; }\nfunction f(intB, intC) { intC = 1;\nself.w|\n}\n}", ["wipe"]],
  ["database shop {\nCREATE TABLE IF NOT EXISTS tools (name TEXT);\nfunction f(intB, intC) { self.sql(intGone) { DELETE FROM tools WHERE '}' = ''; } intC = intGo|; }\n}", ["intGone"]],
  ["database shop {\nCREATE TABLE IF NOT EXISTS tools (name TEXT);\nfunction f(intB, intC) { intC = 1; self.sql() { DELETE FROM intB| } } }", [], ["intB"]],
  [ROWS + "shopMain.first(toolNow); if(toolNow.double?SizeHasValue()) { printLine toolNow.|; }", ["intId", "stringName", "double?Size"]],
  [ROWS + "shopMain.first(toolNow); printLine toolNow.stringN|;", ["stringName"], ["intId"]],
  [ROWS + "shopMain.all()Each(toolOne) { printLine toolOne.Na|; }", ["stringName"], ["intId"]],
  [ROWS + "shopMain.sums(sizesNow); if(sizesNow.double?BiggestHasValue()) { printLine sizesNow.|; }", ["intTotal", "double?Biggest"]],
  [IN_ROWS + "self.sql(row?Last) { SELECT id, id AS number FROM tools LIMIT 1; } intC = 1; if(row?LastHasValue()) { intC = row?Last.| + 1; } } }", ["intId", "intNumber"]],
  [IN_ROWS + "self.sql(row?Last) { SELECT id FROM tools LIMIT 1; } intC = 1; row?LastH|; } }", [], ["intId"]],
  [IN_ROWS + "self.sql(row?Last) { SELECT id FROM tools LIMIT 1; } intC = row?Last.|; } }", [], ["intId"]],
  [IN_ROWS + "intC = 0; self.sql(listRowAll) { SELECT t.id, COUNT(*) AS intUses FROM tools t; } listRowAllEach(rowOne) { intC = rowOne.|; } } }", ["intId", "intUses"], ["stringName"]],
  [IN_ROWS + "self.sql(rowA) { SELECT id FROM tools; } self.sql(rowB) { SELECT name FROM tools; } rowB.stringNameLength(intC); intC = rowA.|; } }", ["intId"], ["stringName"]],
  [MAYBE + "printLine intWalletHal|;", ["intWalletHalf"]],
  [MAYBE + "intWalletHal|", ["intWalletHalf"]],
  [MAYBE + "if(intWalletHal|) { printLine 1; }", ["intWalletHalf"]],
  [MAYBE + "printLine intWalletHalf()|;", ["Or"], ["Abs", "Half"]],
  [MAYBE + "if(intWalletHalf()|) { printLine 1; }", ["HasValue"], ["Over"]],
  [MAYBE + "intWalletHalf(Answer|)", ["int?Answer"], ["intAnswer"]],
  [MAYBE + "listIntPricesEach(Hal|);", [], ["Half"]],
  [MAYBE + "printLine intWalletLeast(nul|);", ["null"]],
  [MAYBE + "int?Age = nul|;", ["null"]],
  ["intWallet = nul|;", [], ["null"]],
  ["function least(intN, int?Low, intOut) { if(Low|) { intOut = 1; } else { intOut = 2; } }", ["int?Low", "int?LowHasValue"]],
  ["model cup { intSize; private function half(intOut) { intOut = 1; } }\ncupA(1); printLine cupA.ha|;", [], ["half"]],
  ["function check(intA, nul|) { if(intAOver(3)) { fail \"big\"; } }", ["null"]],
  [CHECK + "intWalletCh|", ["intWalletCheck"]],
  [CHECK + "intWalletCheck()|", ["Failed"], ["Or", "Abs"]],
  [CHECK + "printLine intWalletCh|;", [], ["intWalletCheck"]],
  [CHECK + "printLine intWallet / 2 | Ch|;", [], ["Check"]],
  [CHECK + "listIntPricesEach(Ch|);", ["Check"]],
  [CHECK + "cupA(1); cupA.ch|", ["check"]],
  [CHECK + "cupA(1); printLine cupA.ch|;", [], ["check"]],
  ["database shop { CREATE TABLE a (b); function f(intB, intC) { SELECT inte| } }", [], ["intWallet"]],
  ["model tool { stringName; intFlutes : > 0 ? f|; }", ["fail"]],
  [TOOL + "toolA(\"x\", 0)|\nprintLine toolA;", ["Failed"], ["Or"]],
  [TOOL + "toolA(\"x\", 1); printLine toolA; toolA.intFlutes(-1)|", ["Failed"], ["Or"]],
  [TOOL + "toolA(\"x\", 1); printLine toolA; toolA.intSlot(-1)|", [], ["Failed"]],
  [TOOL + "toolA(\"x\", 1); printLine toolA; intWalletWithdraw(1, toolA.intFlutes)|", ["Failed"]],
  [TOOL + "toolA(\"x\", 1); printLine toolA; intWalletWithdraw(1, toolA.intSlot)|", [], ["Failed"]],
  [TOOL + "toolA(\"x\", 1); printLine toolA.|;", ["stringName", "intFlutes", "intSlot"]],
  [TOOL + "function make(intN, toolOut) { toolOut(\"x\", intN); } toolA(\"x\", 1); intWalletMake(toolA)|\nprintLine toolA;", ["Failed"]],
  [TOOL + "function make(intN, toolOut) { toolOut(\"x\", 1); toolOut.intFlutes = intN; } toolA(\"x\", 1); intWalletMake(toolA)|\nprintLine toolA;", ["Failed"]],
  ["PricesWh|", ["listIntPricesWhere"]],
  ["if(PricesA|) { printLine 1; }", ["listIntPricesAny"]],
  ["if(NamesEv|) { printLine 1; }", ["listStringNamesEvery"]],
  ["printLine listIntPricesWhere(|);", ["IsAdult", "Over", "Under"], ["intWallet", "listIntPrices"]],
  ["printLine listIntPricesWhere(Ov|);", ["Over"]],
  ["printLine listStringNamesWhere(|);", ["Equals"], ["Over"]],
  ["printLine listIntPricesWhere(this|);", ["thisWithdraw", "thisIsAdult", "thisOver"]],
  ["printLine listIntPricesWhere(thisOver(1) and thisU|);", ["thisUnder"]],
  ["petTom(\"Tom\"); listPetAll(petTom); printLine listPetAllWhere(this.Ag|);", ["intAge", "intAgeWithdraw", "intAgeIsAdult", "intAgeOver"], ["stringName"]],
  ["petTom(\"Tom\"); listPetAll(petTom); listPetAllEach(this.|, printLine);", ["stringName", "intAge"]],
  ["listIntPricesWhere(Over(1), High|);", ["listIntHigh"], ["intHigh"]],
  ["function take(intHave, intN : > 0 ? f|, intLeft) { intLeft = intHave - intN; }", ["fail"]],
  ["function take(intHave, intN : > 0 ?? f|, intLeft) { intLeft = intHave - intN; }", []],
  ["function take(intHave, intN : > 0 ? fail \"no\", intLeft) { intLeft = intHave - intN; } intWalletTake(1, this)|", ["Failed"]],
  ["function take(intHave, intN : > 0 ? 1, intLeft) { intLeft = intHave - intN; } intWalletTake(1, this)|", []],
  ["retu|", [], ["return"]]
];

// The same for .NET: every method and value it offers must compile.
const NET = "target csharp;\nusing System;\nusing System.IO;\nfrom System.Text using StringBuilder as Builder;\n"
  + 'netFile = FileInfo("a");\nnetFolder = netFile.Directory;\nnetLine = Builder();\nstringText = "a"; printLine stringText;\n';
const NET_PLACES = [
  ["printLine File.Ex|;", ["Exists"], ["ReadAllText"]],
  ["printLine File.ReadAllT|;", ["ReadAllText", "ReadAllTextAsync"], ["WriteAllText"]],
  ["File.Del|", ["Delete"], ["Exists"]],
  ["printLine File.|;", ["AppendText"], ["Delete", "Equals", "AppendAllTextAsync"]],
  ["printLine netFile.|;", ["AppendText", "Attributes"], ["ReadAllText", "Delete"]],
  ["printLine netFile.Na|;", ["Name"], ["FullName"]],
  ["netFile.|", ["AppendText"], ["Name"]],
  ["printLine netFolder.Par|;", ["Parent"]],
  ["printLine netFolder.Parent.Na|;", ["Name"]],
  ["netLine.Len|", ["Length"]],
  ["printLine netLine.ToS|;", ["ToString"]],
  ["printLine stringText.Tri|;", ["Trim", "TrimEnd", "TrimStart"]],
  ["printLine Environment.SpecialFolder.Desk|;", ["Desktop", "DesktopDirectory"]],
  ["printLine DateTime.Now.Ye|;", ["Year"]],
  ["printLine Fil|;", ["File", "FileAccess"], ["Stopwatch"]],
  ["netOther = FileInf|; printLine netOther.Name;", ["FileInfo"]],
  ["printLine netF|;", ["netFile", "netFolder"]],
  ["Console.Wri|", [], ["Write", "WriteLine"]]
];

const read = name => { try { return fs.readFileSync(path.join(root, name + ".nl"), "utf8"); } catch { return ""; } };
const offers = source => {
  const at = source.indexOf("|"), whole = (source.slice(0, at) + source.slice(at + 1)).replace(/¦/g, "|"); // ¦ is a real pipe
  const { start, items } = suggest(whole, at, read, /[(.|]/.test(whole[at - 1]) ? whole[at - 1] : "");
  return items.sort((a, b) => a.rank - b.rank).map(i => ({ ...i, whole, start, at }));
};
let failed = 0;
const fail = message => { failed++; console.log("FAIL " + message); };

const programs = [];
for (const [line, first, never = []] of PLACES) {
  const found = offers(START + line + "\n" + all), labels = found.map(i => i.label);
  if (first.length ? first.some((l, i) => labels[i] !== l) : !never.length && labels.length)
    fail(`${line}\n     wanted ${first.join(", ")}\n     got    ${labels.slice(0, 8).join(", ")}`);
  for (const l of never) if (labels.includes(l)) fail(`${line} offers ${l}`);
  for (const item of found) {
    const statement = !/printLine .*\||\(.*\||=.*\|/.test(line);
    // A lone name or keyword still needs the rest of its line, which is for you to write.
    if (item.kind !== "action" && item.kind !== "choice" && (statement || /^(if|function|model)|Prices\|/.test(line))) continue;
    if (/^(function half\(Parts|model cat)/.test(line) || item.label.startsWith("ElseIf") || item.label === "int?Age") continue;
    if (/^if|\{ if\(\w+\||(Where|Every|Any)\(/.test(line) && item.detail !== "test" && item.detail !== "bool" && item.kind !== "choice") continue; // a number needs a test after it
    const inside = item.insert.replace(/\$\{\d+:((?:[^}\\]|\\.)*)\}/g, (_, p) => p === "test" ? "boolMember" : p === "value" ? "1" : p)
      .replace("$0", item.insert.includes("{\n") ? "printLine 1;" : "printLine").replace(/\bintAmount\b|\bintYears\b/g, "1").replace(/\\(.)/g, "$1");
    programs.push({ line, label: item.label, source: item.whole.slice(0, item.start) + inside + item.whole.slice(item.at) });
  }
}
const sharp = [];
for (const [line, first, never = []] of NET_PLACES) {
  const found = offers(NET + line), labels = found.map(i => i.label);
  if (first.some((l, i) => labels[i] !== l)) fail(`${line}\n     wanted ${first.join(", ")}\n     got    ${labels.slice(0, 8).join(", ")}`);
  for (const l of never) if (labels.includes(l)) fail(`${line} offers ${l}`);
  for (const item of found) { // what still needs a value from you is not a whole line yet
    if (item.kind === "word" || /\$0/.test(item.insert)) continue;
    const inside = item.insert.replace(/\$\{\d+:([^}]*)\}/g, "$1");
    sharp.push({ line, label: item.label, source: item.whole.slice(0, item.start) + inside + item.whole.slice(item.at) });
  }
}
const py = `
import json, pathlib, sys
from compiler import compile_source
from core.source import LangError
out = []
for source in json.load(sys.stdin):
    try:
        for target in ("csharp",) if source.startswith("target") else ("python",) if "database " in source else ("csharp", "python"): compile_source(source, target, pathlib.Path("."))
        out.append("")
    except LangError as e: out.append(str(e))
from core.names import ACTIONS
print(json.dumps([out, ACTIONS]))`;
const run = spawnSync(process.env.PYTHON || "python", ["-B", "-c", py],
  { cwd: root, input: JSON.stringify([...programs, ...sharp].map(p => p.source)), encoding: "utf8", env: { ...process.env, PYTHONUTF8: "1" } });
if (run.status) throw new Error(run.stderr);
const [errors, builtin] = JSON.parse(run.stdout);
errors.forEach((e, i) => e && fail(`${[...programs, ...sharp][i].line} -> ${[...programs, ...sharp][i].label}: ${e}`));
for (const name of builtin) if (!ACTIONS[name]) fail(`${name} is an action, but autocomplete does not know it`);
for (const name of Object.keys(ACTIONS)) if (!builtin.includes(name)) fail(`autocomplete offers ${name}, which is not an action`);

// [the program, the text underlined, part of the message]
const { check, place } = require("./problems");
const PROBLEMS = [
  ["intA = 5\nprintLine intA;", "5", "end this line with ;"],
  ["intA = 5 // five\nprintLine intA;", "5", "end this line with ;"],
  ["intTotal = 5;\nprintLine intTotl;", "intTotl", "does not exist here"],
  ["intTotal = 5;", "intTotal", "set but never used"],
  ["intHalf = 7 / 2;\nprintLine intHalf;", "intHalf", "say how to round"],
  ["printLine \"😀\"; intA(/2);", null, "intA"],
  [PAY + "\nintWalletA = 5;\nintWalletAPay(1, intLeft)Failed(stringWhy) { printLine stringWhy; }", null, "intLeft has no value when this fails"],
  ["intA = 5;\r\nprintLine intA | Abs;", "Abs", "as in intAAbs()"],
  ["intAge = 5;\n  if(intAgeWithin(9, 2)) { printLine 1; }", "intAgeWithin", "Within(2, 9)"],
  ["function", null, ""],
  ["using lists;\nlistIntA(1);\nprintLine listIntA;", undefined],
  ["target csharp;\nusing System.IO;\nprintLine File.ReadAllTxt(\"a\");", "File.ReadAllTxt", "did you mean ReadAllText?"],
  ["printLine 1;", undefined],
  ["target csharp;\nusing winui;\nwindow half {\n", null, ""]
];
// Hover and Ctrl+click. [the line, with | in the name; what is shown; the file and line it was made on]
const { find, lineOf } = require("./where");
const OTHER = { "users.nl": "enum role { Guest }\n// Doubles a number\nfunction twice(intN, intOut) { intOut = intN * 2; }",
  "shop.py": "import os\n\ndef with_tax(price):\n    return price", "tools/more.py": "def go():\n    pass" };
const HERE = 15; // the line after START
const LOOKUPS = [
  ["intWalletWith|draw(1, this);", "function withdraw(intBalance, intAmount, intResult)", 1],
  ["intWa|lletWithdraw(1, this);", "intWallet = 100;", 9],
  ["listStringNamesA|t(0, stringOne);", "printLine listStringNamesAt(0);", null],
  ["listStringNamesAt(0, string|One);", "listStringNamesAt(0, stringOne);", HERE],
  ["listStringNamesEach(Sho|ut);", "function shout(stringText, stringOut)", 2],
  ["printLine intWallet / 2 ¦ Rou|nd;", "printLine doubleSizeRound();", null],
  ["petRex.old|er(1, this);", "function older(intYears, petOut)", 5],
  ["printLine petRex.older(1).old|er(2);", "function older(intYears, petOut)", 5],
  ["printLine petRex.int|Age;", "intAge", 5],
  ["printLine pet|Rex;", "petRex(\"Rex\");", 12],
  ["printLine pe|tRex;", "model pet {", 5],
  ["sizeShirt = size.La|rge;", "enum size { Small, Large }", 4],
  ["sizeShirt = si|ze.Large;", "enum size { Small, Large }", 4],
  ["function half(intPart, intOut) { intOut = intPa|rt; }", "function half(intPart, intOut) {", HERE],
  ["loop(1, 3, intRow) { printLine intR|ow; }", "loop(1, 3, intRow) {", HERE],
  ["intWalletWithdraw(1)AtMost(9, intLow);\nprintLine intL|ow;", "intWalletWithdraw(1)AtMost(9, intLow);", HERE],
  ["mapIntAges(\"Ann\", 30); printLine mapIntA|ges;", "mapIntAges(\"Ann\", 30);", HERE],
  ["mapIntAges(\"Ann\", 30); printLine mapIntAgesHa|s(\"x\");", "if(mapIntAgesHas(", null],
  ["mapPetAll(\"a\", petRex); printLine mapP|etAll;", "model pet {", 5],
  ["function ha|lf(intPart, intOut) { }", "function half(intPart, intOut)", HERE],
  ["function gone(intN, intOut) { intOut = 1; }\nintIfGo|ne(this);", "function gone(intN, intOut)", HERE],
  ["using users;\nintWalletTwi|ce(this);", "function twice(intN, intOut)", ["users.nl", 3], "Doubles a number"],
  ["from users using twice as again;\nintWalletAga|in(this);", "function twice(intN, intOut)", ["users.nl", 3]],
  ["using shop;\nprintLine shop.with|_tax(1);", "def with_tax(price)", ["shop.py", 3]],
  ["using tools.more as more;\nprintLine more.g|o();", "def go()", ["tools/more.py", 1]],
  ["// intWalletWith|draw", undefined], ["printLine \"intWal|let\";", undefined], ["print|Line 1;", undefined], ["intWallet(+|5);", undefined],
];
for (const [text, show, made, doc = ""] of LOOKUPS) {
  const marked = START + text, at = marked.indexOf("|"), whole = (marked.slice(0, at) + marked.slice(at + 1)).replace("¦", "|");
  const place = find(whole, at, "here", name => OTHER[name] ?? "")?.places[0];
  const [from, line] = Array.isArray(made) ? made : ["here.nl", made];
  const got = place?.file && [place.file, lineOf(place.file === "here.nl" ? whole : OTHER[place.file], place.at)];
  if (show === undefined ? place : !place?.show.startsWith(show) || !place.doc.includes(doc) || (made === null ? got : got?.[0] !== from || got[1] !== line))
    fail(`looking up ${text}: ${JSON.stringify(place)} ${got}`);
}

// Every file the extension loads must be in the package.
const packed = require("./package.json").files;
for (const name of fs.readdirSync(__dirname).filter(n => n.endsWith(".js") && packed.includes(n)))
  for (const [, needed] of fs.readFileSync(path.join(__dirname, name), "utf8").matchAll(/require\("\.\/(\w+)"\)/g))
    if (!packed.includes(needed + ".js")) fail(`${name} needs ${needed}.js, which is not in the package`);

const file = path.join(root, "unsaved.nl"); // never written: the checker reads the text it is given
Promise.all(PROBLEMS.map(async ([source, under, part]) => {
  const problem = await check(process.env.PYTHON || "python", root, file, source).done;
  if (under === undefined) return problem === null || fail(`${source} should have no problem: ${JSON.stringify(problem)}`);
  if (!problem) return fail(`${source} should have a problem, got ${problem}`);
  const { line, from, to, message } = place(problem, source, file);
  const text = source.split(/\r?\n/)[line].slice(from, to);
  if (under !== null && text !== under || !message.includes(part) || /^line \d/.test(message))
    fail(`${JSON.stringify(source)}\n     underlined ${JSON.stringify(text)}: ${message}`);
})).then(() => {
  const imported = place({ file: path.join(root, "lists.nl"), line: 3, message: "line 3: wrong" }, "intA = 1;\nusing lists;", file);
  if (imported.line !== 1 || imported.message !== "lists.nl, line 3: wrong") fail(`imported file: ${JSON.stringify(imported)}`);
  console.log(`${PLACES.length + NET_PLACES.length} places, ${programs.length + sharp.length} offers compiled, ${PROBLEMS.length + 1} underlines, ${LOOKUPS.length} lookups, ${failed} failed`);
  process.exit(failed ? 1 : 0);
});
