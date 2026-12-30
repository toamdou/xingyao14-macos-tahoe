"""Run generated watchdog with mock radio, pre-sleep profile and virtual time only."""
from pathlib import Path as P
import subprocess as sp,os
src=P(__file__).resolve().parent;d=src.parents[3]/'R33/tmp';os.environ['TMPDIR']=str(d)
s=(d/'wifi.m').read_text();a=s.index('static int linkState');b=s.index('int main(')
s=s[:a]+'''static int ticks,attempts;
static const char *scenario;
static int fakeSleep(unsigned us){ticks++;return 0;}
#define usleep fakeSleep
#define access(p,m) (strcmp(scenario,"off")!=0)
#define getuid() 0
static int linkState(NSString *name){return !strcmp(scenario,"natural") || (!strcmp(scenario,"joined") && attempts);}
static int eligible(CWInterface *wifi,const char *port){return strcmp(scenario,"manual")!=0;}
static id savedProfile(CWInterface *wifi,const char *port){return !strcmp(scenario,"unknown")?nil:@"mock";}
static int join(CWInterface *wifi,const char *port,BOOL probe,id target){
 printf("%d %d\\n",ticks,target!=nil);attempts++;return 0;
}
''' +s[b:]
s=s.replace('CWInterface *wifi=[CWWiFiClient sharedWiFiClient].interface;', 'scenario=argv[2];CWInterface *wifi=nil;')
assert 'performAutoJoinWithParameters:params' not in s and 'sharedWiFiClient' not in s
(d/'mock.m').write_text(s)
sp.run(['clang','-fobjc-arc',d/'mock.m','-framework','Foundation','-framework','CoreWLAN','-o',d/'mock'],check=True)
for scenario,cmd,expect in [('known','W','6 1\n46 0\n110 0'),('unknown','W','6 0\n70 0\n134 0'),('joined','W','6 1'),('natural','W',''),('manual','W',''),('off','W',''),('known','X',''),('known','','')]:
 run=sp.run([d/'mock','--wait',scenario],input=cmd,capture_output=True,text=True,timeout=5,check=True)
 assert run.stdout.strip()==expect,(scenario,run.stdout)
print('8 isolated profile, cancellation, radio and retry schedules passed')
