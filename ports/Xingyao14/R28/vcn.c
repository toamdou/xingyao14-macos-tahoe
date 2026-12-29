#include "phx_vcn_zc_policy.h"
#include <assert.h>
#include <stdio.h>
int main(void){
 PhxVcnZcCache c={0};
 for(int b=1;b<=2;b++){
  uintptr_t base=0x10000000;size_t p=3840*b,y=p*2160,n=y*3/2;
  PhxVcnZcLayout l=phx_vcn_zc_check_layout(base,n,base,p,2160,base+y,p,1080,3840,2160,b,1,0);
  assert(l.eligible && l.map_size<=PHX_VCN_ZC_CACHE_SLOT_STRIDE);
  assert(!phx_vcn_zc_check_layout(base,n-1,base,p,2160,base+y,p,1080,3840,2160,b,1,0).eligible);
  assert(!phx_vcn_zc_check_layout(base,n,base,p,2160,base+y-256,p,1080,3840,2160,b,1,0).eligible);
 }
 for(unsigned i=0;i<16;i++){
  assert(phx_vcn_zc_cache_pick_victim(&c)==i);
  c.slots[i]=(PhxVcnZcCacheSlot){.valid=true,.surf_id=i+1,.base_addr=4096,.map_size=4096,.lru_tick=++c.tick};
  assert(phx_vcn_zc_cache_slot_va(0,i)+PHX_VCN_ZC_CACHE_SLOT_STRIDE<=1ULL<<30);
 }
 assert(phx_vcn_zc_cache_lookup(&c,1,4096,4096,false)==0);
 assert(phx_vcn_zc_cache_pick_victim(&c)==1);
 assert(phx_vcn_zc_cache_lookup(&c,1,4096,4096,true)==-1);
 assert(phx_vcn_zc_cache_lookup(&c,1,8192,4096,false)==-1);
 assert(phx_vcn_zc_cache_lookup(&c,1,4096,8192,false)==-1);
 assert(phx_vcn_zc_cache_find_id(&c,1)==0);
 puts("PASS NV12/P010, 16 slots, LRU, reuse and bounds");
}
