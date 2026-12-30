// General interest is passive. No sleep acknowledgement or assertion is required.
#include <IOKit/IOKitLib.h>
#include <IOKit/IOMessage.h>
static io_object_t xyDisplayNotification;
static void xyDisplayChanged(void *ctx,io_service_t service,natural_t msg,void *arg){
    if(msg==kIOMessageDeviceHasPoweredOn || msg==kIOMessageDeviceWillPowerOff)
        displayEdge();
}
static int xyDisplaySubscribe(IONotificationPortRef port){
    io_service_t wr=IOServiceGetMatchingService(kIOMainPortDefault,IOServiceMatching("IODisplayWrangler"));
    if(!wr)return -1;
    kern_return_t rc=IOServiceAddInterestNotification(port,wr,kIOGeneralInterest,xyDisplayChanged,NULL,&xyDisplayNotification);
    IOObjectRelease(wr);return rc;
}
