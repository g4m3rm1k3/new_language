// Rows get their fields from the SQL
target python;
enum kind { Mill, Drill }
database shop {
    CREATE TABLE IF NOT EXISTS tools (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, note TEXT, feed_max REAL, kind KIND NOT NULL, sharp BOOL NOT NULL);
    CREATE TABLE IF NOT EXISTS uses (tool_id INTEGER NOT NULL REFERENCES tools(id), minutes REAL NOT NULL);

    function add(stringName, kindOne, null) { INSERT INTO tools (name, feed_max, kind, sharp) VALUES (:stringName, 250.5, :kindOne, 1); }
    function use(intTool, doubleMinutes, null) { INSERT INTO uses VALUES (:intTool, :doubleMinutes); }

    // One row, or nothing
    function next(stringName, intOut) {
        intOut = 1;
        self.sql(row?Last) { SELECT id, name FROM tools ORDER BY id DESC LIMIT 1; }
        if(row?LastHasValue() and row?Last.stringNameEquals(stringName)) { fail stringName + " is the last one already"; }
        if(row?LastHasValue()) { intOut = row?Last.intId + 1; }
    }

    // A list of plain rows, and names for its items
    function lines(listStringOut) {
        listStringOut();
        self.sql(listRowTools) { SELECT t.*, u.minutes FROM tools t LEFT JOIN uses u ON u.tool_id = t.id ORDER BY t.id, u.minutes; }
        listRowToolsEach(rowTool) {
            stringLine(rowTool.stringName, +" ", +rowTool.double?FeedMaxOr(0), +" ", +rowTool.double?MinutesOr(0));
            listStringOutAdd(stringLine);
        }
        listRowToolsWhere(rowOne => rowOne.double?MinutesHasValue(), listRowUsed);
        listRowUsedLength(intUsed);
        stringLine("used ", +intUsed);
        listStringOutAdd(stringLine);
        if(intUsedOver(0)) {
            listRowUsedAt(0, rowFirst);
            rowCopy = rowFirst;
            listStringOutAdd(rowCopy.stringName);
            self.sql(stringNote) { SELECT 'seen ' || name FROM tools WHERE id = :rowCopy.intId; }
            listStringOutAdd(stringNote);
        }
    }

    // One row that is always there, with the types written in the SQL
    function summary(stringOut) {
        self.sql(rowAll) { SELECT COUNT(*) AS intTotal, MAX(minutes) AS double?Longest FROM uses ORDER BY intTotal; }
        stringOut("", +rowAll.intTotal, +" uses, longest ", +rowAll.double?LongestOr(0));
    }

    // Named rows can leave
    function all(listToolAll) { SELECT id, name, kind, sharp FROM tools ORDER BY id; }
    function named(stringName, toolOut) {
        self.sql(tool?Found) { SELECT id, name, kind, sharp FROM tools WHERE name = :stringName; }
        if(tool?FoundHasValue()) { return tool?Found; }
        fail "there is no " + stringName;
    }
    function longest(intTool, doubleOut) {
        self.sql(double?Most) { SELECT MAX(minutes) FROM uses WHERE tool_id = :intTool; }
        double?MostOr(-1, doubleOut);
    }
}
function label(stringMark, toolOne, stringOut) { stringOut(stringMark, +toolOne.kindKind, +" ", +toolOne.stringName); }

shopMain(":memory:");
printLine shopMain.next("End mill");
printLine shopMain.summary();
shopMain.add("End mill", kind.Mill);
printLine shopMain.next("Drill");
shopMain.next("End mill", intNo)Failed(stringWhy) { intNo = 0; printLine stringWhy; }
printLine intNo;
shopMain.add("Drill", kind.Drill);
printLine shopMain.lines();
shopMain.use(2, 3.5);
shopMain.use(2, 12);
printLine shopMain.lines();
printLine shopMain.summary();
printLine shopMain.all();
stringMark = "- ";
shopMain.all()Each(toolOne => stringMarkLabel(toolOne), printLine);
shopMain.named("Drill", toolDrill);
printLine toolDrill.boolSharp;
printLine toolDrillToJson();
shopMain.named("Saw", toolDrill)Failed(stringWhy) { printLine stringWhy; }
printLine shopMain.longest(2);
printLine shopMain.longest(1);
