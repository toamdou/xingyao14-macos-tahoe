#pragma once
// P916F-HPT-R internal speakers only. Independent, causal state per channel.
// Attenuate sub-bass, give speech presence a mild relative lift. No extra gain.
struct XYVoice {
    struct Lane { float dc,low,body,air; } state[2];
    unsigned rate;
    void reset() { rate=0; for(auto &s:state) s={}; }
    static float bounded(float v) {
        if (!(v>=-8.0f && v<=8.0f)) return 0.0f;
        return v>.88f?.88f:(v<-.88f?-.88f:v);
    }
    void process(float *samples, unsigned frames, unsigned hz) {
        if (hz!=44100 && hz!=48000) { reset(); return; }
        if (rate!=hz) {reset();rate=hz;}
        const float a=hz==48000?.00847f:.00922f;
        const float b=hz==48000?.03851f:.04184f;
        const float c=hz==48000?.14536f:.15715f;
        const float d=hz==48000?.467f:.495f;
        for(unsigned i=0;i<frames;++i) for(unsigned ch=0;ch<2;++ch) {
            Lane &s=state[ch];
            float x=samples[i*2+ch];
            if (!(x>=-8.f && x<=8.f)) {s={};x=0.f;}
            s.dc+=a*(x-s.dc);
            const float hp=x-s.dc;
            s.low+=b*(hp-s.low);
            s.body+=c*(hp-s.body);
            s.air+=d*(hp-s.air);
            samples[i*2+ch]=bounded(.80f*hp-.09f*s.low+.13f*(s.air-s.body));
        }
        for(auto &s:state){
            if(s.dc<1e-20f&&s.dc>-1e-20f)s.dc=0;
            if(s.low<1e-20f&&s.low>-1e-20f)s.low=0;
            if(s.body<1e-20f&&s.body>-1e-20f)s.body=0;
            if(s.air<1e-20f&&s.air>-1e-20f)s.air=0;
        }
    }
};
