target csharp, python;

loop(1, 30) {
    stringWord = "";
    if(this(%3)Equals(0)) { stringWord(+"Fizz"); }
    if(this(%5)Equals(0)) { stringWord(+"Buzz"); }
    if(stringWordEquals("")) { printLine this; } else { printLine stringWord; }
}

loop(1, 101){
    if(this(%15)Equals(0)){printLine"FizzBuzz";}
    elseIf(this(%3)Equals(0)){printLine"Fizz";}
    elseIf(this(%5)Equals(0)){printLine"Buzz";}
    else { printLine this; }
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

/*
c++ version
#include <iostream>

int main() {
    for (int i = 1; i <= 100; ++i) {
        if (i % 15 == 0) {
            std::cout << "FizzBuzz\n";
        } else if (i % 3 == 0) {
            std::cout << "Fizz\n";
        } else if (i % 5 == 0) {
            std::cout << "Buzz\n";
        } else {
            std::cout << i << '\n';
        }
    }
    return 0;
}
*/

/*
C Sharp version
using System;

for (int i = 1; i <= 100; i++)
{
    if (i % 3 == 0 && i % 5 == 0)
    {
        Console.WriteLine("FizzBuzz");
    }
    else if (i % 3 == 0)
    {
        Console.WriteLine("Fizz");
    }
    else if (i % 5 == 0)
    {
        Console.WriteLine("Buzz");
    }
    else
    {
        Console.WriteLine(i);
    }
}
*/