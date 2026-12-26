target csharp, python;

loop(1, 15) {
    stringWord = "";
    ifThis(%3)Equals(0) { stringWord(+"Fizz"); }
    ifThis(%5)Equals(0) { stringWord(+"Buzz"); }
    ifStringWordEquals("") { thisPrint(); } else { stringWordPrint(); }
}
