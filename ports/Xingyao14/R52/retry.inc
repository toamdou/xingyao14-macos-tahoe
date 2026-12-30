// Simulation candidate. Keep one recovery owner and invalidate on the next sleep.
static int retryBase,restored,tried;
static void retryPanel(unsigned epoch,int final){
    if(epoch!=generation)return;
    if(!gpuSleeping() && get("debug.phx_pm_state")==1 && get("debug.phx_hang_kills")==0){
        if(!restored && tried<2){
            ++tried;
            if(xy51_restore()>0){
                restored=1;
                retryBase=get("debug.nvaccel_iop_ok");
                if(retryBase>=0)resumeFrames(retryBase);
            }
        }
        if(restored && retryBase>=0 && lid()==0 && get("debug.nvaccel_iop_ok")>retryBase)xy51_reveal();
    }
    if(final)xy51_finish();
}
