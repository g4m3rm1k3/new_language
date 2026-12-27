// An empty value may go on into another place that may be empty.
enum size { Small, Large }
model pet { stringName; int?Age : > 0 ? fail "Too young"; double?Weight; string?Note; size?Coat; bool?Tame; }
int?Age;
double?Weight;
string?Note;
size?Coat;
bool?Tame;
petA("Rex", int?Age, double?Weight, string?Note, size?Coat, bool?Tame);
printLine petA;
int?Age = 3; double?Weight = 1.5; string?Note = "good"; size?Coat = size.Large; bool?Tame = true;
petB("Bo", int?Age, double?Weight, string?Note, size?Coat, bool?Tame);
printLine petB;
petB("Bo", petA.int?Age, petA.double?Weight, petA.string?Note, petA.size?Coat, petA.bool?Tame);
printLine petB;
petB.int?Age = int?Age;
printLine petB;
petB.int?Age = petA.int?Age;
if(petB.int?AgeHasValue()) { printLine "wrong"; } else { printLine "empty again"; }
int?Other = petA.int?Age;
printLine int?OtherOr(7);
petB.int?Age(4);
if(petB.int?AgeHasValue()) {
    int?Same = petB.int?Age;
    printLine int?SameOr(0);
    petC("Cy", petB.int?Age);
    printLine petC;
}
int?Low = -1;
petB("Di", int?Low)Failed(stringWhy) { printLine stringWhy; }
listPetAll(petA, petB);
listPetAllEach(petOne) {
    petD(petOne.stringName, petOne.int?Age);
    printLine petD;
}
function copy(intStart ?? 0, petOut) {
    petOut("Ed");
    int?N;
    if(intStartOver(0)) { int?N = intStart; }
    petOut.int?Age = int?N;
}
int?Age = petA.int?Age;
printLine int?AgeCopy();
