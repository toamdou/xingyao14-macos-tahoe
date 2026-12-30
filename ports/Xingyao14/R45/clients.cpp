// Read only aggregate counts. No stream, tap, bundle names or samples.
#include <CoreAudio/CoreAudio.h>
#include <cstdio>
#include <vector>
static bool get(AudioObjectID id,UInt32 key,UInt32 &value){
 AudioObjectPropertyAddress a{key,kAudioObjectPropertyScopeGlobal,kAudioObjectPropertyElementMain};
 UInt32 size=sizeof(value);
 return !AudioObjectGetPropertyData(id,&a,0,nullptr,&size,&value)&&size==sizeof(value);
}
int main(int argc,char**argv){
 if(argc!=2)return 64;
 unsigned driver=0;char extra;
 if(sscanf(argv[1],"%u%c",&driver,&extra)!=1||driver==0)return 64;
 AudioObjectPropertyAddress a{kAudioHardwarePropertyProcessObjectList,kAudioObjectPropertyScopeGlobal,kAudioObjectPropertyElementMain};
 UInt32 size=0;
 if(AudioObjectGetPropertyDataSize(kAudioObjectSystemObject,&a,0,nullptr,&size)||!size||size%sizeof(AudioObjectID))return 1;
 std::vector<AudioObjectID> ids(size/sizeof(AudioObjectID));
 if(AudioObjectGetPropertyData(kAudioObjectSystemObject,&a,0,nullptr,&size,ids.data()))return 2;
 unsigned other=0,inputs=0,hal=0,errors=0;
 for(unsigned i=0;i<size/sizeof(AudioObjectID);i++){
  UInt32 pid,out,in;
  if(!get(ids[i],kAudioProcessPropertyPID,pid)||!get(ids[i],kAudioProcessPropertyIsRunningOutput,out)||!get(ids[i],kAudioProcessPropertyIsRunningInput,in)){++errors;continue;}
  if(pid==driver)hal+=!!out;else {other+=!!out;inputs+=!!in;}
 }
 printf("hal_outputs=%u other_outputs=%u other_inputs=%u unknown=%u\n",hal,other,inputs,errors);
 return errors||!hal?3:0;
}
