#import <Foundation/Foundation.h>
#import <CoreVideo/CoreVideo.h>
#include "phx_vcn_client.h"
int main(void){@autoreleasepool{
 PhxVcnClient c={0}; if(phx_vcn_open(&c))return 1;
 printf("build %u\n",c.kext_build);int rc=2;
 CVPixelBufferRef bufs[17]={0};
 NSDictionary *attrs=@{(id)kCVPixelBufferIOSurfacePropertiesKey:@{},(id)kCVPixelBufferBytesPerRowAlignmentKey:@256,(id)kCVPixelBufferPlaneAlignmentKey:@4096};
 for(int i=0;i<17;i++){
  int w=i<2?3840:1280,h=i<2?2160:720;
  if(CVPixelBufferCreate(NULL,w,h,i==1?kCVPixelFormatType_420YpCbCr10BiPlanarVideoRange:kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange,(__bridge CFDictionaryRef)attrs,&bufs[i]))goto done;
  IOSurfaceRef s=CVPixelBufferGetIOSurface(bufs[i]);
  for(int j=0;j<2;j++){
   PhxVcnZcSurf z={0};if(!phx_vcn_zc_begin(&c,s,w,h,i==1?2:1,true,false,&z)){printf("rejected %d bpr=%zu offset=%td\n",i,IOSurfaceGetBytesPerRowOfPlane(s,0),(char*)IOSurfaceGetBaseAddressOfPlane(s,0)-(char*)IOSurfaceGetBaseAddress(s));goto done;}
   bool cached=z.cached;phx_vcn_zc_end(&c,&z);if(!cached)goto done;
  }
 }
 printf("hits=%llu misses=%llu evicts=%llu\n",c.zc_cache.hits,c.zc_cache.misses,c.zc_cache.evicts);
 if(c.zc_cache.hits!=17||c.zc_cache.misses!=17||c.zc_cache.evicts!=1)goto done;
 phx_vcn_zc_cache_flush(&c);for(int i=0;i<16;i++)if(c.zc_cache.slots[i].valid)goto done;
 rc=0;
done:phx_vcn_close(&c);for(int i=0;i<17;i++)if(bufs[i])CVPixelBufferRelease(bufs[i]);return rc;
}}
