#include <CoreFoundation/CoreFoundation.h>
#include <IOKit/IOKitLib.h>
#include <dispatch/dispatch.h>
#include <sys/sysctl.h>
#include <spawn.h>
#include <sys/wait.h>
#include <fcntl.h>
#include <signal.h>
static unsigned generation;
static int get(const char *key){int v=-1;size_t size=sizeof v;return sysctlbyname(key,&v,&size,NULL,0)?-1:v;}
#include "wake.h"
int main(void){sampleLink();printf("active wifi before sleep=%d\n",wireless[0]!=0);return !wireless[0];}
