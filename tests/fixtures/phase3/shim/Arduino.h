#include <cstdio>
#include <iostream>
struct Port {
 void begin(int){}
 void println(const char* line){std::cout << line << std::endl;}
 int available(){return std::cin.peek()!=EOF;}
 int read(){return std::cin.get();}
} Serial;
void analogReadResolution(int){}
int analogRead(int){return 2048;}
