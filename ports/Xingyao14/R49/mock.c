#include <stdio.h>
#include <string.h>
#include <assert.h>
#include <unistd.h>
#include <errno.h>
#include <time.h>
#include <fcntl.h>
#define CFSTR(s) s
#define open(...) (-1)
#define access(...) 1
#define safeRuntime() 1
#define flag(...) 1
#define numberFor(...) 4LL
#define gpuSleeping() 0
#define lid() closed
static unsigned generation=1;
static int closed,frames=32754,blank=1,writes,dark;
static int get(const char *s){if(strstr(s,"pm_state"))return 1;if(strstr(s,"dcn_s0i3"))return 3;if(strstr(s,"iop_ok"))return frames;if(strstr(s,"bl_dark"))return dark;return 0;}
static int sysctlbyname(const char *s,char *buf,size_t *n,int *v,size_t len){
 if(!v){snprintf(buf,*n,"slider=1024 blanked=%d",blank);return 0;}
 assert(!strcmp(s,"debug.xy48_training") && *v==2);writes++;return 0;
}
#include "retained.h"
int main(void){retained(1,32684,1);assert(writes==1);
 blank=0;retained(1,32684,2);blank=1;closed=1;retained(1,32684,2);closed=0;
 dark=1;retained(1,32684,4);dark=0;retained(0,32684,4);retained(1,32754,8);assert(writes==1);puts("retained OLED retry and five exclusions OK");}
