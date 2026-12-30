"""Build a paired helper in a separate staging directory. Do not edit the R32 sealed payload."""
import subprocess as sp,os,sys,shutil
from pathlib import Path as P
src=P(__file__).resolve().parent;root=src.parents[3];out=root/'R33';tmp=out/'tmp';base=src.parent/'R32';os.environ['TMPDIR']=str(tmp)
s=(base/'wifi.m').read_text()
s=s.replace('- (void)activate;', '''- (void)activate;
- (id)currentKnownNetworkProfile;
- (void)setTargetNetworkProfile:(id)profile;''')
s=s.replace('static int join(CWInterface *wifi,const char *port,BOOL probe) {','''static id savedProfile(CWInterface *wifi,const char *port){
 if(![wifi.interfaceName isEqualToString:@(port)] || !wifi.powerOn || linkState(wifi.interfaceName)!=1)return nil;
 if(!dlopen("/System/Library/PrivateFrameworks/CoreWiFi.framework/CoreWiFi", RTLD_LOCAL|RTLD_LAZY))return nil;
 id<WirelessJoin> iface=[NSClassFromString(@"CWFInterface") new];
 if(![(id)iface respondsToSelector:@selector(currentKnownNetworkProfile)] || ![(id)iface respondsToSelector:@selector(activate)] || ![(id)iface respondsToSelector:@selector(invalidate)])return nil;
 @try { [iface activate];return [iface currentKnownNetworkProfile]; }
 @catch(NSException *ex){return nil;}
 @finally {[iface invalidate];}
}
static int join(CWInterface *wifi,const char *port,BOOL probe,id target) {''')
s=s.replace('[params setMode:1];','''[params setMode:1];
        if(target && [(id)params respondsToSelector:@selector(setTargetNetworkProfile:)])[params setTargetNetworkProfile:target];''').replace('join(wifi,"",YES)','join(wifi,"",YES,nil)')
a=s.index('    if(argc!=3');b=s.index('        os_log',a)
s=s[:a]+'''    if(argc!=3 || getuid()!=0 || (strcmp(argv[1],"--wait") && strcmp(argv[1],"--wake")))return 64;
    id profile=nil;
    if(!strcmp(argv[1],"--wait")){
        if(!access("/Users/Shared/gpu/wifi-rejoin-off",F_OK))return 0;
        profile=savedProfile(wifi,argv[2]);
        alarm(0);
        char cmd=0;
        if(read(STDIN_FILENO,&cmd,1)!=1 || cmd!='W')return 0;
        alarm(55);
    }
    for(int i=0;i<3;i++) {
        int slices=i==0?6:((i==1 && profile)?40:64);
        for(int j=0;j<slices;j++){
            usleep(250000);
            if(getppid()==1 || !access("/Users/Shared/gpu/wifi-rejoin-off",F_OK))return 0;
            if(linkState(@(argv[2]))==1)return 0;
        }
        if(!eligible(wifi,argv[2]))break;
        int rc=join(wifi,argv[2],NO,i==0?profile:nil);
''' +s[b:]
(tmp/'wifi.m').write_text(s)
s=(base/'wake.h').read_text();a=s.index('    if(wireless[0] && joining==0)');b=s.index('    unsigned token=generation;',a);launch=s[a:b];s=s[:a]+'''    if(joining>0 && wakeSocket>=0){
        char cmd='W';
        if(send(wakeSocket,&cmd,1,0)!=1)cancelJoin();
        closeSocket();
    } else startJoin(0);
''' +s[b:]
launch=launch.replace('"--wake",wireless', 'waiting?"--wait":"--wake",wireless').replace('        int error=posix_spawnattr_setsigdefault','''        posix_spawn_file_actions_t actions;
        if(posix_spawn_file_actions_init(&actions)){posix_spawnattr_destroy(&attr);return;}
        int pair[2]={-1,-1},on=1;
        int error=waiting && (socketpair(AF_UNIX,SOCK_STREAM,0,pair) ||
            setsockopt(pair[0],SOL_SOCKET,SO_NOSIGPIPE,&on,sizeof on) ||
            fcntl(pair[0],F_SETFD,FD_CLOEXEC)<0 ||
            posix_spawn_file_actions_adddup2(&actions,pair[1],STDIN_FILENO) ||
            posix_spawn_file_actions_addclose(&actions,pair[1]));
        error=error || posix_spawnattr_setsigdefault''').replace('args[0],NULL,&attr','args[0],&actions,&attr').replace('        posix_spawnattr_destroy(&attr);','''        posix_spawn_file_actions_destroy(&actions);
        posix_spawnattr_destroy(&attr);
        if(pair[1]>=0)close(pair[1]);
        if(error && pair[0]>=0)close(pair[0]);''').replace('            joining=child;', '            joining=child;wakeSocket=pair[0];').replace('if(joining==child)joining=0;', 'if(joining==child){joining=0;closeSocket();}').replace('        wireless[0]=0;','        if(!waiting)wireless[0]=0;')
s=s.replace('static void cancelJoin(void){','''static int wakeSocket=-1;
static void closeSocket(void){if(wakeSocket>=0){close(wakeSocket);wakeSocket=-1;}}
static void cancelJoin(void){
    closeSocket();''').replace('static void beforeSleep(void){','static void startJoin(int waiting){\n'+launch+'}\nstatic void beforeSleep(void){').replace('    sampleLink();','    sampleLink();startJoin(1);').replace('static void afterWake(void){\n    if(!safeRuntime())return;','static void afterWake(void){\n    if(!safeRuntime()){cancelJoin();return;}')
(tmp/'wake.h').write_text(s)
shutil.copy(root/'R32/tmp/xywake.c',tmp/'xywake.c')
for name,flags in [('xywake',['-fblocks','-DXY_PANEL_RESUME','-I'+str(base),'-I'+str(src.parent/'R28/src/Wake'),'-I'+str(src.parent/'R28/src'),tmp/'xywake.c','-framework','IOKit','-framework','CoreFoundation']),('xy-wifi-wake',['-fobjc-arc',tmp/'wifi.m','-framework','Foundation','-framework','CoreWLAN'])]:
 sp.run(['clang','-O2','-Wall','-Werror',*flags,'-o',out/name],check=True)
 sp.run(['codesign','-fs','-',out/name],check=True);sp.run(['codesign','--verify','--strict',out/name],check=True)
sp.run([out/'xy-wifi-wake','--check'],check=True)
