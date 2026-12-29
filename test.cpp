#include "resource_balance.hpp"
#include <cassert>
#include <cstdio>
using namespace resource_trade;
int main(){
    std::array<Modifier,8> entries{};
    Modifiers m{entries.data(),8,8};
    entries[7].value=signature*one;
    Deltas d{};
    constexpr int rates[]={0,25,50,80};
    for(int base:{0,15,25,50,80}) for(int code=0;code<16384;code++){
        for(int i=0;i<7;i++)
            entries[i].value=(tag(i)+rates[(code>>(2*i))&3]-base)*one;
        assert(decode(m,d));
        std::array<Entry,8> goods{};
        for(auto& slot:goods) slot={100*one,42};
        Pool pool{nullptr,goods.data(),8,8};
        apply(pool,d,base*1000);
        assert(goods[0].value==100*one);
        for(int i=0;i<7;i++) {
            assert(goods[i+1].value==(100-rates[(code>>(2*i))&3])*one);
            assert(goods[i+1].metadata==42);
        }
    }
    entries[7].value=0;
    assert(!decode(m,d));
    entries[7].value=signature*one;
    entries[0]=entries[1];
    assert(!decode(m,d));
    assert(retained(60000,30)==10000 && retained(10000,-50)==one && retained(90000,30)==0);
    puts("PASS: 81,920 base-law and resource combinations, bounds, missing and duplicate signatures");
}
