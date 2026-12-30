#include "XingyaoPanelBridge.cpp"
#include <Library/plugin_start.cpp>
extern "C" {
kern_return_t _start(kmod_info_t *k, void *d) { return XingyaoPanelBridge_kern_start(k, d); }
kern_return_t _stop(kmod_info_t *k, void *d) { return XingyaoPanelBridge_kern_stop(k, d); }
KMOD_EXPLICIT_DECL(local.xingyao.PanelBridge, "1.6.0", _start, _stop)
__private_extern__ kmod_start_func_t *_realmain = _start;
__private_extern__ kmod_stop_func_t *_antimain = _stop;
__private_extern__ int _kext_apple_cc = __APPLE_CC__;
}
