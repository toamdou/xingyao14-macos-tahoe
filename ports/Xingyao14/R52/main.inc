int main(int argc,char **argv){
 int rounds=atoi(argv[1]),mode=atoi(argv[4]);frameAt=atoi(argv[2]);gpuAt=atoi(argv[3]);closed=(mode<1||mode>3)&&mode!=8;clockms=-1;
 power(NULL,0,kIOMessageSystemWillSleep,NULL);
 for(int i=0;i<rounds;i++){
  count++;if(i==rounds-1&&mode>=1&&mode<=3)break;pm=bits[i%54];for(int n=0;n<span[i%54]*4;n++)check(0,NULL);
  assert(armed && !requests && !pairs && !attempts);
 }
 clockms=0;closed=0;pm=0;
 if(mode==8)key=1;if(mode==1)key=1;if(mode==2)pin=8;if(mode==3)pin=0;if(mode==4)failed=1;
 check(0,NULL);int before=requests;
 if(mode==5)closed=1;
 power(NULL,0,mode==9?kIOMessageSystemWillNotSleep:kIOMessageSystemHasPoweredOn,NULL);
 if(mode==6)generation++;
 if(mode==7){closed=1;run(5000);closed=0;}
 run(20000);
 printf("cycles=%d mode=%d frame=%d gpu=%d promote=%d restores=%d pairs=%d reveal=%dms pending=%d\n",rounds,mode,frameAt,gpuAt,before,restores,pairs,firstLight,waiting||down);
 int candidate=atoi(argv[5]);
 assert(before==(mode==9||(!candidate&&mode==8)?0:1));
 int negative=mode==4||mode==5||mode==6||frameAt==99999;
 int timeout=frameAt==12000||gpuAt==6000;
 assert((firstLight<0)==(negative||(!candidate&&timeout)));
 assert(attempts<=1);if(mode==4||mode==5)assert(!attempts);
}
