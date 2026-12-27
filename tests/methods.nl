// A database whose functions hold statements with SQL between them, and private functions.
target python;
model tool { intId; stringName; double?Size; }
database shop {
    CREATE TABLE IF NOT EXISTS tools (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, size REAL);
    CREATE TABLE IF NOT EXISTS log (what TEXT NOT NULL, n INTEGER);

    private function note(stringWhat, intNumber, intChanged) { INSERT INTO log VALUES (:stringWhat, NULLIF(:intNumber, 0)); }

    function add(stringName, intId) {
        double?Size = 2.5;
        selfTogether {
            self.sql(intId) { INSERT INTO tools (name, size) VALUES (trim(:stringName), :double?Size) RETURNING id; }
            self.note("add", intId, intChanged);
            self.sql() { INSERT INTO log VALUES ('twice }', 1); }
        }
    }

    // comment first
    function remove(intId, intLeft) {
        /* and { here */
        loop(1, 2) { if(thisEquals(2)) { self.note("trying", this, intChanged); } }
        self.sql(intGone) { DELETE FROM tools WHERE id = :intId; }
        if(intGoneEquals(0)) { fail "no such tool"; }
        self.sql(intLeft) { SELECT COUNT(*) FROM tools; }
    }
    function all(listToolAll) { SELECT * FROM tools ORDER BY id; }
    function labels(intMin ?? 1, stringOut) {
        self.all()Where(toolOne => toolOne.intIdOver(intMin - 1))Each(toolOne => toolOne.stringName, listStringNames);
        listStringNamesToJson(stringOut);
    }
    function logged(listStringAll) { SELECT what FROM log; }
}
shopMain(":memory:");
printLine shopMain.add(" Drill ");
intTwo = 0;
shopMain.add("Drill", intTwo)Failed(stringWhy) { printLine stringWhy; }
printLine intTwo;
printLine shopMain.add("Mill");
printLine shopMain.all();
printLine shopMain.labels();
intLeft = -1;
shopMain.remove(9, intLeft)Failed(stringWhy) { printLine stringWhy; }
printLine intLeft;
printLine shopMain.remove(1);
printLine shopMain.logged();
