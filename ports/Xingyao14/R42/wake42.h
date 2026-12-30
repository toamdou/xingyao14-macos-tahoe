#pragma once
#include <stdbool.h>
#include <string.h>
#include <stdio.h>
static bool xyPin(const char *diag,unsigned pin){
    const char *wake=strstr(diag," | wake: ");
    if(!wake || (pin!=0 && pin!=8))return false;
    const char *entry=strstr(wake,pin?" wp8=0x":" wp0=0x");
    unsigned v=0;
    return entry && sscanf(entry+7,"%8x",&v)==1 && v!=0xffffffffu && (v&0x30000000u);
}
