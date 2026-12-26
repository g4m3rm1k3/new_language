// Text into a list, and lines where every call names its answer.
model pet { stringName; intAge = 1; function older(intYears, petOut) { petOut = self; petOut.intAge(+intYears); } function label(stringOut) { stringOut = self.stringName + "?"; } }
function withdraw(intBalance, intAmount : > 0 ? fail "nothing to take", intLeft) { if(intAmountOver(intBalance)) { fail "not enough"; } intLeft = intBalance - intAmount; }
function shout(stringText, stringMark ?? "!", stringOut) { stringOut = stringText + stringMark; }
function words(stringText, listStringOut) { stringTextSplit(newLine)Split(" ", listStringOut); }

function pageOf(stringRaw, listStringOut) { stringRawFromJson(listStringOut); }
stringRaw = '["the cat\nsat  down\r\n\nend\n"]';
stringRawPageOf(listStringPages);
listStringPagesAt(0, stringPage);

// one text
stringPageSplit(newLine, listStringRows);
printLine listStringRows;
printLine listStringRowsLength();
printLine stringPageSplit(" ")Length();
stringCode = "G1,X5,,Y";
stringCodeSplit(",", listStringParts);
printLine listStringParts;
stringMark = "5,";
printLine stringCodeSplit(stringMark);
printLine stringCodeSplit(stringMark + ",");
printLine stringCodeSplit("nope");
printLine stringCodeSplit();
stringEmpty = "";
printLine stringEmptySplit(newLine)Length() + stringEmptySplit(",")Length() + stringEmptySplit()Length();
printLine "a" + "b" | Split;
printLine "a-" + "b" | Split("-");

// a list of texts: the pieces come in one list
listStringRowsSplit(" ", listStringWords);
printLine listStringWords;
printLine listStringWordsSplit()Length();
listStringRowsEach(Split(" "), listStringAgain);
if(listStringAgainEquals(listStringWords)) { printLine "same"; }
listStringRowsEach(Split, listStringSingles);
printLine listStringSinglesAt(4);
printLine stringPageWords();

// each step names its answer
stringPageSplit(newLine, listStringA)Split(" ", listStringB)Split(, listStringC);
printLine listStringALength(); printLine listStringBLength(); printLine listStringCLength();
intWallet = 100;
intWalletWithdraw(30, intOne)Withdraw(20, intTwo)Withdraw(10, intThree);
printLine intOne; printLine intTwo; printLine intThree;
intWalletWithdraw(30)Withdraw(20, intMiddle)Withdraw(10, intEnd);
printLine intMiddle; printLine intEnd;
petRex("Rex");
petRex.older(2, petOld).older(3, petOlder).label(stringWho)Shout("!", stringLoud)Shout("?", stringAsk);
printLine petOld.intAge + petOlder.intAge; printLine stringWho; printLine stringLoud; printLine stringAsk;

// the last step can be anything
stringPageSplit(newLine, listStringLines)Each(printLine this + ".");
stringPageSplit(newLine, listStringTop)Each(Shout, listStringShouts);
printLine listStringTopLength(); printLine listStringShouts;
stringPageSplit(newLine, listStringOwn)Each(Shout, this);
printLine listStringOwn;
stringPageSplit(newLine, listStringBlock)Each(stringRow) { print stringRowLength(); }
printLine;
stringPageSplit(newLine, listStringFull)Where(Equals("end"), listStringEnds)Length(intEnds);
printLine listStringFullLength(); printLine intEnds;
stringPageSplit(newLine, listStringMore)Add("more");
printLine listStringMoreAt(end);
stringSums = "12 5 x";
stringSumsSplit(" ", listStringSums)At(0, stringFirst)Int(int?First);
printLine listStringSums; printLine int?FirstOr(0) + stringFirstLength();
stringSumsSplit(" ", listStringBits)At(1, stringBit => printLine "bit " + stringBit);
printLine listStringBitsLength();

// when a step fails
intKeep = 0; intLast = 0;
intWalletWithdraw(30, intKeep)Withdraw(500, intLast)Failed(stringWhy) { printLine stringWhy; }
printLine intKeep; printLine intLast;
intWalletWithdraw(-1, intFresh)Withdraw(5, intNext)Failed(stringWhy) { printLine stringWhy; intFresh = 1; intNext = 2; }
printLine intFresh + intNext;
loop(1, 2) { stringCodeSplit(",", listStringIn)Length(intIn); printLine intIn + listStringInLength(); }
