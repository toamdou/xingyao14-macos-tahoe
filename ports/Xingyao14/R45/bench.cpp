#include "engine.hpp"
#include "factory_params.hpp"
#include <cstdio>
#include <chrono>
#include <cassert>
#include <cmath>
#include <initializer_list>
int main(int argc,char**argv){
 assert(argc==2);unsigned seed=7;
 for(auto mode:{0,1,2,3}){
  xyaudio::Engine e;assert(e.Load(argv[1]));e.SetParams(xyaudio::factoryPreset[mode]);
  float l[4096],r[4096];
  for(int kind:{0,1,2}){
   auto t=std::chrono::steady_clock::now();int frames=0;
   for(int block=0;block<72;block++){
    int n=kind==0?(block*137%1055)+1:512;
    for(int i=0;i<n;i++){
     seed=1664525u*seed+1013904223u;l[i]=kind==2?0:float(int(seed))/4294967296.f;r[i]=-l[i]*0.5f;
    }
    if(kind==0 && block==4)l[0]=NAN;
    e.Process(l,r,n);frames+=n;
    fwrite(l,4,n,stdout);fwrite(r,4,n,stdout);
   }
   fprintf(stderr,"mode=%d kind=%d ns/frame=%.1f\n",mode,kind,std::chrono::duration<double,std::nano>(std::chrono::steady_clock::now()-t).count()/frames);
  }
 }
}
