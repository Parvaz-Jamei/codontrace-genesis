#include "Controller.h"
#include <iostream>
#include <string>
int main() {
  decision::Session state;
  std::string line;
  char output[80];
  while (std::getline(std::cin,line)) {
    const bool ok=line.size()<=34 && state.process(line.c_str(),2048U,output);
    std::cout << (ok?output:"ERR") << '\n';
  }
}
