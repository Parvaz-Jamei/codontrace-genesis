#pragma once
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "Policy.h"

namespace decision {
static_assert(Slots >= 1 && Slots <= 8 && Window <= 20 && Threshold <= 100 && Policy <= 15, "invalid model");
struct Record { unsigned tick, cue, side; };
struct Session {
  Record ring[Slots] = {};
  unsigned used = 0, cursor = 0, tick = 0, cue = 0;
  int action = -1;
  bool pending = false;

  bool process(const char *line, unsigned adc, char (&reply)[80]) {
    const size_t n = strlen(line);
    if (!strcmp(line, "R")) {
      *this = Session{};
      snprintf(reply, sizeof reply, "READY %u %u %u %u %u", Policy, Slots, Window, Threshold, (unsigned)Tables);
      return true;
    }
    // C followed by one initial bit and pairs of opcode (0..3), bit.
    if (n >= 4 && n <= 34 && !(n % 2) && line[0]=='C') {
      unsigned value = line[1]-'0';
      if (value>1) return false;
      for (size_t i=2;i<n;i+=2) {
        const unsigned op=line[i]-'0', bit=line[i+1]-'0';
        if (op>3 || bit>1) return false;
        value=(Tables>>(4*op+2*value+bit))&1U;
      }
      snprintf(reply,sizeof reply,"C %u",value);
      return true;
    }
    if (n<3 || line[1]<'0' || line[1]>'9' || line[2]<'0' || line[2]>'9') return false;
    const unsigned seq=(line[1]-'0')*10+line[2]-'0';
    if (seq!=tick || tick>=20) return false;
    if (line[0]=='F') {
      if (!pending || n!=4 || (line[3]!='0' && line[3]!='1')) return false;
      const bool found=line[3]=='1';
      if (action<0 && found) return false;
      if (action>=0) {
        ring[cursor]={tick,cue,static_cast<unsigned>(found?action:1-action)};
        cursor=(cursor+1)%Slots;
        if (used<Slots) ++used;
      }
      pending=false;
      snprintf(reply,sizeof reply,"OK %u",tick++);
      return true;
    }
    if (pending) return false;
    if (line[0]=='D' && n==4 && line[3]>='0' && line[3]<='3') cue=line[3]-'0';
    else if (line[0]=='A' && n==3 && adc<=4095) cue=adc/1024;
    else return false;
    const unsigned innate=(Policy>>cue)&1U;
    unsigned votes[2]={1,1};
    ++votes[innate];
    for (unsigned i=0;i<used;++i) {
      const auto& r=ring[i];
      if (r.cue==cue && tick-r.tick<=Window) ++votes[r.side];
    }
    unsigned choice=votes[0]==votes[1]?innate:unsigned(votes[1]>votes[0]);
    unsigned total=votes[0]+votes[1];
    const auto gate=[](unsigned op,unsigned a,unsigned b)->unsigned {
      return (Tables>>(4*op+2*a+b))&1U;
    };
    const unsigned guess=gate(2,innate,gate(0,gate(2,choice,innate),total>3));
    action=(total==3 || 100*votes[choice]>=Threshold*total)?int(guess):-1;
    pending=true;
    snprintf(reply,sizeof reply,"D %u %u %u %d %u %u",tick,cue,guess,action,votes[guess],total);
    return true;
  }
};
}
