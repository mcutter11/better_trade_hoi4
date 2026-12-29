#include "resource_balance.hpp"
#include "sdk/blitzlink.hpp"
#include <cstring>
#include <cwchar>

namespace {
using namespace resource_trade;
// Only the retained-share calculation in the cd8b country resource update.
// No change to the source executable, multiplayer transport or saved game format.
constexpr unsigned char original[]={
    0xb9,0xa0,0x86,0x01,0x00,0x8b,0xd1,0x48,0x2b,0x10,0x79,0x06,0x33,0xff,0x8b,0xd7,
    0xeb,0x09,0x48,0x3b,0xd1,0x48,0x0f,0x4f,0xd1,0x33,0xff,0x49,0x8b,0xce,
    0xe8,0x25,0x45,0xf0,0xff};
using Scale=void (*)(Pool*,Amount);
Scale vanilla{};
unsigned char* site{};
std::array<unsigned char,sizeof(original)> replacement{};

void allocateResources(Pool* pool,const Modifiers* mods,Amount minExport) noexcept {
    Deltas delta{};
    if(pool->count==8 && mods && decode(*mods,delta)) apply(*pool,delta,minExport);
    else vanilla(pool,retained(minExport,0));
}

bool changeShareCalculation(const unsigned char* expected,const unsigned char* next) {
    if(std::memcmp(site,expected,sizeof(original))) return false;
    DWORD old{};
    if(!VirtualProtect(site,sizeof(original),PAGE_EXECUTE_READWRITE,&old)) return false;
    std::memcpy(site,next,sizeof(original));
    FlushInstructionCache(GetCurrentProcess(),site,sizeof(original));
    DWORD unused{};
    VirtualProtect(site,sizeof(original),old,&unused);
    return true;
}
void shutdown() {
    changeShareCalculation(replacement.data(),original);
}
}

BLITZLINK_PLUGIN_V1(const BlitzLinkHostV1* host,BlitzLinkCallbacksV1* callbacks) {
    if(!host || host->abi!=1 || host->size<sizeof(*host) || !callbacks ||
       std::wcscmp(host->gameVersion,L"1.20.2.1")) return 0;
    auto base=reinterpret_cast<unsigned char*>(GetModuleHandleW(nullptr));
    auto dos=reinterpret_cast<const IMAGE_DOS_HEADER*>(base);
    auto nt=reinterpret_cast<const IMAGE_NT_HEADERS64*>(base+dos->e_lfanew);
    if(nt->OptionalHeader.SizeOfImage<0xd2155b) return 0;
    site=base+0xd21538;
    vanilla=reinterpret_cast<Scale>(base+0xc25a80);
    // The game has just fetched min_export. Pass the pool, country modifier
    // vector and unmodified minimum to the version-specific calculation.
    constexpr unsigned char args[]={
        0x4c,0x8b,0x00,                         // r8 = *rax
        0x49,0x8d,0x95,0xb8,0x05,0x00,0x00,     // rdx = country modifiers
        0x49,0x8b,0xce,                         // rcx = pool
        0x48,0xb8};
    constexpr unsigned char finish[]={0xff,0xd0,0x33,0xff}; // call, restore zero in edi
    replacement.fill(0x90);
    auto target=&allocateResources;
    std::memcpy(replacement.data(),args,sizeof(args));
    std::memcpy(replacement.data()+sizeof(args),&target,sizeof(target));
    std::memcpy(replacement.data()+sizeof(args)+sizeof(target),finish,sizeof(finish));
    if(!changeShareCalculation(original,replacement.data())) return 0;
    callbacks->onShutdown=shutdown;
    return 1;
}
