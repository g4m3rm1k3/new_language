// A database: SQL in the program, checked before it runs.
target python;
enum kind { Mill, Drill }
model tool {
    intId;
    stringName;
    kindOf;
    double?Size : > 0 ? fail "Too thin";
    boolSharp = true;
    listDoubleFeeds;
}

database shop {
    // the tables; "don't } worry"
    CREATE TABLE IF NOT EXISTS tools (
        id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, of TEXT NOT NULL CHECK (of IN ('Mill', 'Drill')), -- a note; with }
        size REAL, sharp INTEGER NOT NULL, feeds TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS log (at INTEGER PRIMARY KEY, what TEXT);

    function add(toolNew, intId) {
        INSERT INTO tools (name, of, size, sharp, feeds)
        VALUES (:toolNew.stringName, :toolNew.kindOf, :toolNew.double?Size, :toolNew.boolSharp, :toolNew.listDoubleFeeds)
        RETURNING id;
    }
    function all(listToolAll) { SELECT * FROM tools ORDER BY id; }
    function named(stringName, toolOut) { SELECT * FROM tools WHERE name = :stringName; }
    function like(stringPart, listStringNames) { SELECT name FROM tools WHERE name LIKE '%' || :stringPart || '%' AND ':x }' <> ''; }
    function count(intCount) { SELECT COUNT(*) FROM tools; }
    function kinds(listKindAll) { SELECT DISTINCT of FROM tools ORDER BY of }
    function hasSharp(boolOut) { SELECT EXISTS (SELECT 1 FROM tools WHERE sharp = 1); }
    function average(doubleSize) { SELECT AVG(size) FROM tools; }
    function dull(boolSharp, intId, intChanged) { UPDATE tools SET sharp = :boolSharp WHERE id >= :intId; }
    function note(stringWhat, intChanged) { INSERT INTO log (what) VALUES (:stringWhat); }
    function notes(listStringAll) { SELECT what FROM log ORDER BY at; }
    function thin(intChanged) { UPDATE tools SET size = -1; }
}

function addBoth(shopMain, stringOne, stringTwo, intOut) {
    shopMainTogether {
        toolOne(0, stringOne, kind.Mill);
        shopMain.add(toolOne, intOut);
        toolTwo(0, stringTwo, kind.Mill);
        shopMain.add(toolTwo, intOut);
        return intOut;
    }
}

shopMain(":memory:");
printLine shopMain.count();
toolA(0, "Rough", kind.Mill, 10);
toolA.listDoubleFeedsAdd(100);
toolA.listDoubleFeedsAdd(250.5);
printLine shopMain.add(toolA);
toolB(0, "It's; } odd", kind.Drill);
shopMain.add(toolB, intId);
printLine intId;
shopMain.all(listToolAll);
listToolAllEach(printLine);
printLine shopMain.named("Rough");
shopMain.named("' OR 1=1 --", toolA)Failed(stringWhy) { printLine stringWhy; }
shopMain.add(toolA, intId)Failed(stringWhy) { printLine stringWhy; }
printLine shopMain.like("o");
printLine shopMain.kinds();
printLine shopMain.hasSharp();
printLine shopMain.average();
printLine shopMain.dull(false, 1);
printLine shopMain.hasSharp();
shopMainAddBoth("One", "Two", intLast);
printLine intLast;
shopMainAddBoth("Three", "One", intLast)Failed(stringWhy) { printLine stringWhy; }
printLine shopMain.count();
shopMainTogether {
    shopMain.note("kept", intDone);
    shopMainTogether { shopMain.note("lost", intDone); shopMain.add(toolA, intId); } Failed() { shopMain.note("undone", intDone); }
}
printLine shopMain.notes();
shopMain.thin(intDone);
printLine shopMain.named("One")Or(toolB);
shopMain.named("One", toolA)Failed(stringWhy) { printLine stringWhy; }
shopOther = shopMain;
printLine shopOther.count();
