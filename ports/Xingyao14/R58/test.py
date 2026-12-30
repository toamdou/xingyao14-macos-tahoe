from pathlib import Path as P
import os,subprocess as sp
s=P(__file__).resolve().parent;d=s.parents[3]/'R58';t=d/'tmp';os.environ['TMPDIR']=str(t)
exec((s.parent/'R56/testpoll.py').read_text().replace("/'R56'","/'R58'"))
(t/'pending.cpp').write_text('''#include "mailbox.hpp"
#include <cassert>
int main(){
 xy58::Pending p;assert(p.ready(0));p.sent(0);
 for(int i=0;i<39;++i){assert(!p.ready(0));assert(!p.expired());}
 assert(!p.ready(~0u));assert(p.ready(1));p.sent(0);
 for(int i=0;i<40;++i){assert(!p.ready(0));assert(p.expired()==(i==39));}
 p.sent(1);assert(p.ready(1));
}''');sp.run(['clang++','-std=c++17','-Werror','-I',s,t/'pending.cpp','-o',t/'pending'],check=True);sp.run([t/'pending'],check=True)
print('Pending and late SMU response gates OK')
