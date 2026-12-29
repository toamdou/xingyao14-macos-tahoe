#include <sys/sysctl.h>
#include <stdint.h>
#include <stdio.h>
#include <math.h>
#include <unistd.h>
#include <string.h>
static int status(void){char b[512]={0};size_t n=sizeof b;if(sysctlbyname("debug.phxfb_gamma_stat",b,&n,0,0))return -1;puts(b);if(strstr(b,"sleep=1")||!strstr(b,"en=1 nogamma=0"))return -1;if(strstr(b,"active=1 bypass=0 mode=2 "))return 1;return strstr(b,"active=0 bypass=1 mode=0 ")?0:-1;}
static int curve(double exponent){uint16_t table[3][256];for(int c=0;c<3;c++)for(int i=0;i<256;i++)table[c][i]=lround(pow(i/255.,exponent)*65535.);if(sysctlbyname("debug.xy_gamma_lut",0,0,table,sizeof table)){perror("gamma");return -1;}usleep(300000);return status();}
int main(int argc,char **argv){if(argc!=2)return 2;int before=status();if(before<0)return 3;
 if(!strcmp(argv[1],"restore"))return curve(1.)!=0;
 if(before!=0)return 4;
 if(!strcmp(argv[1],"test")){int active=curve(1.02);int restored=curve(1.);return active!=1||restored!=0;}
 if(!strcmp(argv[1],"soft")){if(curve(.96)==1)return 0;curve(1.);return 1;}return 2;}
