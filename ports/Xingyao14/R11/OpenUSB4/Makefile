SDK := $(shell xcrun --show-sdk-path)
MACOS_MIN ?= 15.5
KEXT := build/OpenUSB4.kext
BIN  := $(KEXT)/Contents/MacOS/OpenUSB4

COMMON_FLAGS := \
	-arch x86_64 \
	-mmacosx-version-min=$(MACOS_MIN) \
	-isysroot $(SDK) \
	-mkernel \
	-DKERNEL -DKERNEL_PRIVATE -DDRIVER_PRIVATE -DAPPLE -DNeXT \
	-fno-builtin -fno-common -fno-stack-protector \
	-Wall -Wextra -Wno-deprecated-declarations -Wno-inconsistent-missing-override -O2 \
	-I$(SDK)/System/Library/Frameworks/Kernel.framework/Headers \
	-I$(SDK)/System/Library/Frameworks/Kernel.framework/PrivateHeaders

CXXFLAGS := $(COMMON_FLAGS) -std=gnu++17 -fno-exceptions -fno-rtti -fno-use-cxa-atexit -fapple-kext
CFLAGS   := $(COMMON_FLAGS) -std=gnu11

LDFLAGS := \
	-arch x86_64 \
	-mmacosx-version-min=$(MACOS_MIN) \
	-isysroot $(SDK) \
	-Xlinker -kext \
	-nostdlib \
	-lkmodc++ -lkmod

.PHONY: all clean check

all: $(BIN)

AMD := build/OpenUSB4AMD.kext
.PHONY: amd test-amd
amd: $(AMD)/Contents/MacOS/OpenUSB4AMD

$(AMD)/Contents/MacOS/OpenUSB4AMD: Phoenix.cpp Phoenix.hpp USB4Regs.hpp OpenUSB4_info.c Info.plist amd_plist.py Makefile | build
	mkdir -p $(AMD)/Contents/MacOS
	python3 amd_plist.py $(AMD)/Contents/Info.plist
	clang++ $(CXXFLAGS) -c Phoenix.cpp -o build/Phoenix.o
	clang $(CFLAGS) -DPHOENIX_ONLY -c OpenUSB4_info.c -o build/AMD_info.o
	clang++ $(LDFLAGS) build/Phoenix.o build/AMD_info.o -o $@
	codesign --force -s - $(AMD)

test-amd: amd
	clang++ -std=c++17 -Wall -Wextra -Werror PhoenixTest.cpp -o build/PhoenixTest
	build/PhoenixTest
	plutil -lint $(AMD)/Contents/Info.plist
	codesign --verify --strict $(AMD)
	file $(AMD)/Contents/MacOS/OpenUSB4AMD

build:
	mkdir -p build

.PHONY: amd-lab
amd-lab: $(BIN)
	mkdir -p build/PhoenixLab/OpenUSB4.kext/Contents/MacOS
	cp $(BIN) build/PhoenixLab/OpenUSB4.kext/Contents/MacOS/
	python3 amd_plist.py build/PhoenixLab/OpenUSB4.kext/Contents/Info.plist lab
	codesign --force -s - build/PhoenixLab/OpenUSB4.kext
	codesign --verify --strict build/PhoenixLab/OpenUSB4.kext

build/OpenUSB4.o: OpenUSB4.cpp Phoenix.hpp PhoenixProtocol.hpp OpenUSB4.hpp USB4Regs.hpp TBReportNodes.hpp TBNetwork.hpp | build
	clang++ $(CXXFLAGS) -c OpenUSB4.cpp -o $@

build/XDomain.o: XDomain.cpp OpenUSB4.hpp Phoenix.hpp PhoenixProtocol.hpp USB4Regs.hpp TBNetwork.hpp | build
	clang++ $(CXXFLAGS) -c XDomain.cpp -o $@

build/TBNetwork.o: TBNetwork.cpp TBNetwork.hpp OpenUSB4.hpp | build
	clang++ $(CXXFLAGS) -c TBNetwork.cpp -o $@

build/TBReportNodes.o: TBReportNodes.cpp TBReportNodes.hpp USB4Regs.hpp | build
	clang++ $(CXXFLAGS) -c TBReportNodes.cpp -o $@

build/BridgePrep.o: BridgePrep.cpp BridgePrep.hpp USB4Regs.hpp | build
	clang++ $(CXXFLAGS) -c BridgePrep.cpp -o $@

build/OpenUSB4_info.o: OpenUSB4_info.c | build
	clang $(CFLAGS) -c OpenUSB4_info.c -o $@

$(BIN): build/OpenUSB4.o build/XDomain.o build/TBNetwork.o build/TBReportNodes.o build/BridgePrep.o build/OpenUSB4_info.o Info.plist
	mkdir -p $(KEXT)/Contents/MacOS
	cp Info.plist $(KEXT)/Contents/Info.plist
	clang++ $(LDFLAGS) build/OpenUSB4.o build/XDomain.o build/TBNetwork.o build/TBReportNodes.o build/BridgePrep.o build/OpenUSB4_info.o -o $(BIN)
	@echo "Built $(KEXT) successfully."

check: $(BIN)
	plutil -lint $(KEXT)/Contents/Info.plist
	file $(BIN)
	nm -u $(BIN)

clean:
	rm -rf build
