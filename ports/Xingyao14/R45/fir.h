#pragma once
#include <immintrin.h>
// Vectorize across output samples to preserve the original double sum order.
// Include the previous block in the silence check so tails are never cut off.
__attribute__((target("avx2,no-fma")))
static void xyFir(float *out,const float *buf,const float *h,int n,int taps){
    bool silent=true;
    for(int i=1-taps;i<n;++i)if(buf[i]!=0.0f){silent=false;break;}
    if(silent){std::memset(out,0,size_t(n)*sizeof(float));return;}
    int i=0;
    for(;i+16<=n;i+=16){
        __m256d a=_mm256_setzero_pd(),b=a,c=a,d=a;
        for(int j=0;j<taps;++j){
            const auto k=_mm256_set1_pd(h[j]);const float *p=buf+i-j;
            a=_mm256_add_pd(a,_mm256_mul_pd(k,_mm256_cvtps_pd(_mm_loadu_ps(p))));
            b=_mm256_add_pd(b,_mm256_mul_pd(k,_mm256_cvtps_pd(_mm_loadu_ps(p+4))));
            c=_mm256_add_pd(c,_mm256_mul_pd(k,_mm256_cvtps_pd(_mm_loadu_ps(p+8))));
            d=_mm256_add_pd(d,_mm256_mul_pd(k,_mm256_cvtps_pd(_mm_loadu_ps(p+12))));
        }
        _mm_storeu_ps(out+i,_mm256_cvtpd_ps(a));_mm_storeu_ps(out+i+4,_mm256_cvtpd_ps(b));
        _mm_storeu_ps(out+i+8,_mm256_cvtpd_ps(c));_mm_storeu_ps(out+i+12,_mm256_cvtpd_ps(d));
    }
    for(;i<n;i++){
        double sum=0;for(int j=0;j<taps;j++)sum+=double(h[j])*buf[i-j];out[i]=float(sum);
    }
}
