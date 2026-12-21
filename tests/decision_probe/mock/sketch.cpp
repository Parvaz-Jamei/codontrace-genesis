#include "DecisionProbe.ino"
int main() {
  setup();
  while (std::getline(std::cin,Serial.in)) {
    Serial.in+='\n';
    Serial.cursor=0;
    loop();
  }
}
