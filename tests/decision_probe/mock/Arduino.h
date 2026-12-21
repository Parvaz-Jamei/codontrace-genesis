// Host-only test double. No hardware evidence.
#pragma once
#include <cstdio>
#include <iostream>
#include <string>
struct FakePort {
  std::string in;
  size_t cursor = 0;
  void begin(int) {}
  bool available() const { return cursor < in.size(); }
  int read() { return in.at(cursor++); }
  void println(const char* x) { std::cout << x << std::endl; }
  void printf(const char* format, unsigned a, unsigned b) { std::printf(format,a,b); }
};
static FakePort Serial;
inline void analogReadResolution(int) {}
inline unsigned analogRead(int) {
  static unsigned i=0;
  static const unsigned samples[]={0,1023,1024,2047,2048,3071,3072,4095};
  return samples[i++%8];
}
inline unsigned analogReadMilliVolts(int) {return 1000;}
