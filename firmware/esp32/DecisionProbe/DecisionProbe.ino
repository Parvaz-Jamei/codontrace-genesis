// Bench-only UART interface. No actuator outputs or radio.
#include <Arduino.h>
#include "Controller.h"
static decision::Session session;
static char line[35], reply[80];
static size_t used;
static bool discard;
void setup() {
  Serial.begin(115200);
  analogReadResolution(12);
}
void loop() {
  while (Serial.available()) {
    const int c=Serial.read();
    if (c=='\n') {
      line[used]=0;
      const bool sample=!discard && used==3 && line[0]=='S';
      if (sample) line[0]='A';
      const unsigned adc=(!discard && line[0]=='A')?analogRead(35):0;
      if (!discard && session.process(line,adc,reply)) {
        if (sample) {
          // A separate conversion, never used to reconstruct the decision.
          const unsigned mv=analogReadMilliVolts(35);
          Serial.printf("S %u %u ",adc,mv);
        }
        Serial.println(reply);
      }
      else Serial.println("ERR");
      used=0;
      discard=false;
    } else if (c<32 || c>126 || used>=sizeof(line)-1) {
      discard=true;
    } else if (!discard) line[used++]=char(c);
  }
}
