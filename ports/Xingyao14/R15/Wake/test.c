#include <assert.h>
static int calls,reads,start,waits;
static int get(const char *key){return ++reads>=start?12:10;}
static void resumePair(void){calls++;}
static void usleep(int us){assert(us==20000); waits++;}
#include "resume.h"
int main(void){
    for(start=1;start<=131;start++){
        calls=reads=waits=0;
        assert(resumeFrames(10)==(start<=130?12:10));
        assert(calls==1+(start>40)+(start>100));
        assert(waits==start-1);
    }
}
