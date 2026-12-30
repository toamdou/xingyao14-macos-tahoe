#pragma once
namespace xy58 {
// Called under smuLock. Do not send another request until the old one has completed.
struct Pending {
    bool waiting{false};
    unsigned checks{0};
    void sent(unsigned response){waiting=!response;checks=0;}
    bool ready(unsigned response){
        if(waiting && response && response!=~0u)waiting=false;
        return !waiting;
    }
    bool expired(){return ++checks>=40;}
};
}
