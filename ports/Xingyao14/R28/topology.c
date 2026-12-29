#include <IOKit/IOKitLib.h>
#include <stdio.h>
#include "phx_metal/phx_native_abi.h"
int main(void){
 io_service_t s=IOServiceGetMatchingService(kIOMainPortDefault,IOServiceMatching("PhxBringup"));
 if(!s)return 1;
 io_connect_t c=0; kern_return_t r=IOServiceOpen(s,mach_task_self(),PHXN_UC_TYPE,&c); IOObjectRelease(s);
 if(r){fprintf(stderr,"open %x\n",r);return 2;}
 struct phx_topology t={0};size_t n=sizeof(t);
 r=IOConnectCallStructMethod(c,PHXN_SEL_TOPOLOGY,NULL,0,&t,&n);IOServiceClose(c);
 if(r||n!=sizeof(t)||!phx_topology_valid(&t)){fprintf(stderr,"read %x %zu\n",r,n);return 3;}
 uint32_t a[32];memcpy(a,&t,sizeof(t));for(int i=0;i<32;i++)printf("%u%c",a[i],i==31?'\n':' ');
}
