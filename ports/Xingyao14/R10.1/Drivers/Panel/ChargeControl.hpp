#pragma once

#include <IOKit/IOLib.h>
#include <sys/errno.h>
#include <sys/sysctl.h>

namespace charge {
constexpr uint16_t dataPort = 0x68;
constexpr uint16_t commandPort = 0x6c;
constexpr uint8_t inputFull = 2;
constexpr uint8_t outputFull = 1;
IOLock *lock;
bool writeEnabled;

struct Policy {
    uint8_t enabled, start, discharge;
    bool operator==(const Policy &other) const {
        return enabled == other.enabled && start == other.start && discharge == other.discharge;
    }
};

uint8_t in(uint16_t port) {
    uint8_t byte;
    __asm__ volatile("inb %1, %0" : "=a"(byte) : "Nd"(port) : "memory");
    return byte;
}

void out(uint16_t port, uint8_t byte) {
    __asm__ volatile("outb %0, %1" : : "a"(byte), "Nd"(port) : "memory");
}

bool readyForInput() {
    for (unsigned i = 0; i < 500; ++i) {
        const auto status = in(commandPort);
        if (status == 0xff || (status & outputFull)) return false;
        if (!(status & inputFull)) return true;
        IODelay(10);
    }
    return false;
}

// Reject stale or unsolicited output instead of flushing another owner's bytes.
bool exchange(uint8_t command, uint8_t argument, uint8_t *reply) {
    if (!readyForInput()) return false;
    out(commandPort, command);
    if (!readyForInput()) return false;
    out(dataPort, argument);
    if (!reply) {
        if (!readyForInput()) return false;
        IOSleep(5);
        return readyForInput();
    }
    for (unsigned i = 0; i < 1000; ++i) {
        const auto status = in(commandPort);
        if (status == 0xff) return false;
        if (status & outputFull) {
            *reply = in(dataPort);
            return true;
        }
        IODelay(10);
    }
    return false;
}

bool read(Policy &policy) {
    return exchange(0xf1, 0x12, &policy.enabled) && exchange(0xf1, 0x13, &policy.start) &&
        exchange(0xf1, 0x14, &policy.discharge) && policy.enabled <= 1 &&
        policy.start <= 100 && policy.discharge <= 100 &&
        (!policy.enabled || (policy.start != 0 && policy.start <= policy.discharge));
}

bool setThreshold(uint8_t command, uint8_t value) {
    uint8_t echo;
    return exchange(command, value, &echo) && echo == value;
}

int status SYSCTL_HANDLER_ARGS {
    Policy value {};
    IOLockLock(lock);
    const bool ok = read(value);
    IOLockUnlock(lock);
    if (!ok) return EIO;
    char result[96];
    const auto length = snprintf(result, sizeof(result), "enabled=%u charge_below=%u discharge_above=%u",
        value.enabled, value.start, value.discharge);
    return SYSCTL_OUT(req, result, length + 1);
}

int setLimit SYSCTL_HANDLER_ARGS {
    int value = -1;
    if (req->newptr) {
        const auto error = SYSCTL_IN(req, &value, sizeof(value));
        if (error) return error;
        if (value != 0 && value != 80) return EINVAL;
    }

    IOLockLock(lock);
    Policy before {}, repeat {}, after {};
    if (!read(before)) {
        IOLockUnlock(lock);
        return EIO;
    }
    const int previous = before.enabled ? (before.start == 80 && before.discharge == 100 ? 80 : -1) : 0;
    if (req->oldptr || !req->newptr) {
        const auto error = SYSCTL_OUT(req, &previous, sizeof(previous));
        if (error || !req->newptr) {
            IOLockUnlock(lock);
            return error;
        }
    }
    if (!read(repeat) || !(before == repeat)) {
        IOLockUnlock(lock);
        return EIO;
    }
    const Policy expected = value ? Policy {1, 80, 100} : Policy {0, 0, 0};
    bool ok = before == expected;
    if (!ok && value) {
        // Raise the discharge threshold first. The T1 change must not start
        // active discharging while we're changing an existing policy.
        ok = setThreshold(0xf3, 100) && setThreshold(0xf2, 80) &&
            (before.enabled || exchange(0xf1, 0x11, nullptr));
    } else if (!ok) {
        ok = exchange(0xf1, 0x10, nullptr);
    }
    const bool confirmed = read(after) && after == expected;
    IOLockUnlock(lock);
    if (!ok || !confirmed) {
        SYSLOG("xycharge", "charge policy did not complete; read debug.xingyao_charge_status before retrying");
        return EIO;
    }
    return 0;
}

SYSCTL_PROC(_debug, OID_AUTO, xingyao_charge_status, CTLTYPE_STRING | CTLFLAG_RD | CTLFLAG_LOCKED,
    0, 0, status, "A", "Xingyao PMC2 charge policy");
SYSCTL_PROC(_debug, OID_AUTO, xingyao_charge_limit, CTLTYPE_INT | CTLFLAG_RW | CTLFLAG_LOCKED,
    0, 0, setLimit, "I", "Xingyao 80 percent charge limit (0 resets; 80 enables)");

void start() {
    if (!checkKernelArgument("-xychargeprobe")) return;
    uint32_t eax, ebx, ecx, edx;
    __asm__ volatile("cpuid" : "=a"(eax), "=b"(ebx), "=c"(ecx), "=d"(edx) : "a"(0), "c"(0));
    if (ebx != 0x68747541 || edx != 0x69746e65 || ecx != 0x444d4163) return;
    __asm__ volatile("cpuid" : "=a"(eax), "=b"(ebx), "=c"(ecx), "=d"(edx) : "a"(1), "c"(0));
    // Exact H255 CPUID of the P916F-HPT-R used to recover this interface.
    if (eax != 0x00a70f52) return;
    lock = IOLockAlloc();
    if (!lock) return;
    sysctl_register_oid(&sysctl__debug_xingyao_charge_status);
    writeEnabled = checkKernelArgument("-xychargewrite");
    if (writeEnabled) sysctl_register_oid(&sysctl__debug_xingyao_charge_limit);
    SYSLOG("xycharge", "PMC2 interface registered, writes %s", writeEnabled ? "on request" : "disabled");
}
}
