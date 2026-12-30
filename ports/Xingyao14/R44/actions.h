#pragma once
#include <string.h>
// bit 0 display-only button, bits 1/2 explicit lid sleep/display, bit 3 native open.
static int actionChange(int old,const char *key,const char *value){
    if(old<0 || old>13 || (old&6)==6)return -1;
    if(!strcmp(key,"press")){
        if(!strcmp(value,"sleep"))return old&~1;
        if(!strcmp(value,"display"))return old|1;
    } else if(!strcmp(key,"close")){
        if(!strcmp(value,"system"))return old&~6;
        if(!strcmp(value,"sleep"))return (old&~6)|2;
        if(!strcmp(value,"display"))return (old&~6)|4;
    } else if(!strcmp(key,"open")){
        if(!strcmp(value,"assist"))return old&~8;
        if(!strcmp(value,"system"))return old|8;
    }
    return -1;
}
enum LidEvent { NoEvent, DisplayOff, SystemSleep, Assist };
static enum LidEvent lidEvent(int mode,int prior,int closed,int nativeSleep){
    if(mode<0 || mode>13 || (mode&6)==6 || prior<0 || closed<0 || closed==prior)return NoEvent;
    if(!closed)return (mode&8)?NoEvent:Assist;
    if(nativeSleep!=0)return NoEvent;
    if((mode&6)==2)return SystemSleep;
    return (mode&6)==4?DisplayOff:NoEvent;
}
