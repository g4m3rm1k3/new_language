target csharp, python;

loop(1, 30) {
    stringWord = "";
    ifThis(%3)Equals(0) { stringWord(+"Fizz"); }
    ifThis(%5)Equals(0) { stringWord(+"Buzz"); }
    ifStringWordEquals("") { print this; } else { print stringWord; }
}
loop(1, 101){
    ifThis(%15)Equals(0){print"FizzBuzz";}
    elseIfThis(%3)Equals(0){print"Fizz";}
    elseIfThis(%5)Equals(0){print"Buzz";}
    else { print this; }
}

/*
python version
for i in range(1, 101):
    if i % 3 == 0 and i % 5 == 0:
        print("FizzBuzz")
    elif i % 3 == 0:
        print("Fizz")
    elif i % 5 == 0:
        print("Buzz")
    else:
        print(i)
*/