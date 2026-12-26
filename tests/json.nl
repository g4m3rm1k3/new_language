// JSON into models and lists, and every way it can be wrong.
enum size { Small, Large }
model tag { stringWord; int?Count; }
model pet { stringName; intAge = 1; double?Weight; size?Coat; sizeBed = size.Large; boolTame = true; string?ShortNote; listTagAll; listStringToys; listSizeSeen; }
model home { petFirst; stringStreet; }

function readPet(stringRaw, petOut) { stringRawFromJson(petOut); }
function petWhy(stringRaw, stringOut) { stringOut = "fine"; stringRawFromJson(petNew)Failed(stringWhy) { stringOut = stringWhy; return stringOut; } if(petNew.intAgeOver(1000)) { stringOut = "old"; } }
function homeWhy(stringRaw, stringOut) { stringOut = "fine"; stringRawFromJson(homeNew)Failed(stringWhy) { stringOut = stringWhy; return stringOut; } if(homeNew.petFirst.intAgeOver(1000)) { stringOut = "old"; } }

stringOne = '{"Name": "Rex"}';
stringOneFromJson(petRex);
printLine petRex;
stringAll = '{"name":"Rex","AGE":3,"weight":4,"coat":" small ","bed":"SMALL","tame":false,"shortNote":"a \"b\" \\ !","all":[{"word":"x"},{"count":2,"word":"y"}],"toys":["ball",""],"seen":["Large","small"]}';
stringAllReadPet(petAll);
printLine petAll;
if(petAll.size?CoatHasValue()) { printLine petAll.size?Coat; if(petAll.size?CoatEquals(size.Small)) { printLine "short hair"; } else { printLine "long hair"; } }
printLine petRex.size?CoatOr(size.Large);
stringEmpty = '{"Name":"Rex", "weight":null, "coat":null, "short_note":null}';
stringEmptyFromJson(petEmpty);
printLine petEmpty;
stringHome = '{"first":{"name":"Rex"},"street":"High St"}';
stringHomeFromJson(homeNew);
printLine homeNew;
listStringPets('[{"name":"A"},{"name":"B","age":-2}]');
listStringPetsAt(0)FromJson(listPetTwo);
printLine listPetTwo;
stringNumbers = "[1, 2, -3]";
stringNumbersFromJson(listIntNumbers);
printLine listIntNumbers;
stringNumbersFromJson(listDoubleNumbers);
printLine listDoubleNumbersSum();
size?Shirt;
printLine size?ShirtOr(size.Small);
size?Shirt = size.Large;
if(size?ShirtHasValue()) { printLine size?Shirt; }

listStringBad("", "{", "nope", "[]", "null", "3", "NaN", '{"name":1}', '{"name":null}', "{}", '{"nope":1}', '{"name":"a","NAME":"b"}',
    '{"name":"a","age":1.5}', '{"name":"a","age":1.0}', '{"name":"a","age":1e2}', '{"name":"a","age":3000000000}', '{"name":"a","age":true}', '{"name":"a","age":"1"}', '{"name":"a","age":null}',
    '{"name":"a","weight":1e999}', '{"name":"a","weight":"1"}', '{"name":"a","weight":NaN}', '{"name":"a","tame":1}', '{"name":"a","coat":"Blue"}', '{"name":"a","coat":1}', '{"name":"a","seen":["Large",null]}',
    '{"name":"a","toys":{}}', '{"name":"a","toys":["b",2]}', '{"name":"a","all":[{"word":"b"},{}]}', '{"name":"a","all":[{"word":"b","count":"c"}]}', '{"name":"a","all":[{"word":"b","x":1}]}',
    '{"name":"a",}', '{"name":"a"} x', '{"name":"\ud800"}', '{"\ud800":1}', '{"name":"a","age":-0}', "{'name':1}", '{"name":"a"} ');
listStringBadEach(PetWhy, printLine);
stringBadHome = '{"first":{"name":"a","toys":[1]},"street":""}';
printLine stringBadHomeHomeWhy();
stringBadHome = '{"first":{},"street":""}';
printLine stringBadHomeHomeWhy();
stringLetters = '["\u00e9😀", "\ud83d\ude00"]';
stringLettersFromJson(listStringLetters);
printLine listStringLettersAt(0)Length();
if(listStringLettersAt(1)Equals("😀")) { printLine "the same letter"; }
