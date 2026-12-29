#pragma once
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstddef>

namespace resource_trade {
using Amount=std::int64_t;
constexpr Amount one=100000;
constexpr int resources=7;
struct Entry { Amount value; Amount metadata; };
struct Pool { void* type; Entry* entries; int capacity,count; };
struct Modifier { unsigned id,pad; Amount value; };
struct Modifiers { Modifier* entries; int capacity,count; };
static_assert(offsetof(Pool,count)==20 && offsetof(Modifiers,count)==12);
static_assert(sizeof(Entry)==16 && sizeof(Modifier)==16);

// Inert scripted country modifiers carry one distinct integer per resource.
// Require the complete set and a separate signature before changing a pool.
constexpr int signature=18273;
constexpr int tag(int i){return 14100+200*i;}
using Deltas=std::array<int,resources>;
inline bool decode(const Modifiers& mods,Deltas& out) {
    if(!mods.entries || mods.count<8 || mods.count>32768) return false;
    unsigned seen=0;
    bool signedSet=false;
    for(int j=0;j<mods.count;j++) {
        auto raw=mods.entries[j].value;
        if(raw==signature*one) signedSet=true;
        if(raw<(tag(0)-80)*one || raw>(tag(6)+80)*one || raw%one) continue;
        int value=int(raw/one);
        int i=(value-tag(0)+100)/200;
        int diff=value-tag(i);
        if(diff>80 || diff< -80) continue;
        if(seen&(1u<<i)) return false;
        seen|=1u<<i;
        out[i]=diff;
    }
    return signedSet && seen==127;
}
inline Amount retained(Amount base,int diff){
    return one-std::clamp<Amount>(base+diff*1000,0,one);
}
inline void apply(Pool& pool,const Deltas& delta,Amount base) {
    for(int i=0;i<resources;i++){
        auto& v=pool.entries[i+1].value;
        v=v*retained(base,delta[i])/one;
    }
}
}
