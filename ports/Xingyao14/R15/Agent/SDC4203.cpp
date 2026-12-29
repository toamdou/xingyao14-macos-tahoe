#include "phx_drr_policy.h"
#include <cstdio>
#include <cassert>
using namespace phxdrr;
int main(){for(unsigned hz=48;hz<=120;hz++){
 auto plan=phx_drr_compute_plan(120000,1920,hz*1000,48000,true);
 assert(plan.valid && plan.vtotal_min_reg==plan.vtotal_max_reg && plan.vtotal_lines==plan.vtotal_max_reg+1);
 if(hz%12==0)printf("%u Hz: %u lines, min=max=%u, ctrl=%x\n",hz,plan.vtotal_lines,plan.vtotal_min_reg,plan.vtotal_ctrl);
 }for(unsigned mode=60000;mode<=120000;mode+=60000) for(unsigned idle=0;idle<=1;idle++){
 auto plan=phx_drr_auto_plan(120000,1920,mode,48000,true,true,0,48,1500,1000000000ull+idle*1500000000ull,1000000000ull);
 assert(plan.target_mhz==(idle?48000:mode));printf("mode=%u idle=%u target=%u total=%u\n",mode,idle,plan.target_mhz,plan.vtotal_lines);}}
