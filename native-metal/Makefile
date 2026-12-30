# PhxNativeMetal — Milestones 0 + 1 + 2 + 3 + 4 Makefile
# (macOS x86_64, minos 15.0, ZERO Vulkan / RADV / libnvmtl_translate / libLLVM)

CC          := /usr/bin/clang
CXX         := /usr/bin/clang++
CFLAGS      := -std=c11 -arch x86_64 -mmacosx-version-min=15.0 \
               -Wall -Wextra -Werror -Wshadow -Wconversion -Wno-sign-conversion \
               -MMD -MP -O2 -g -Iinclude
CXXFLAGS    := -std=c++20 -arch x86_64 -mmacosx-version-min=15.0 \
               -Wall -Wextra -Werror -Wno-unused-parameter -Wno-missing-field-initializers \
               -MMD -MP -O2 -g -Iinclude
OBJCXXFLAGS := -std=c++20 -fobjc-arc -arch x86_64 -mmacosx-version-min=15.0 \
               -Wall -Wextra -Werror -Wno-unused-parameter -Wno-missing-field-initializers \
               -MMD -MP -O2 -g -Iinclude
SANFLAGS    := -fsanitize=address,undefined -fno-omit-frame-pointer
FRAMEWORKS  := -framework IOKit -framework CoreFoundation
RENDER_FW   := $(FRAMEWORKS) -framework IOSurface
BUNDLE_FW   := -framework Metal -framework Foundation -framework IOKit -framework IOSurface -framework CoreFoundation
APPS_FW     := $(BUNDLE_FW) -framework QuartzCore -framework CoreImage -framework CoreVideo -framework CoreGraphics

BUILD_DIR   := build
SRC_BACKEND := src/backend/phx_va_alloc.c src/backend/phx_transport.c
SRC_PM4     := src/pm4/gfx11_pm4.c
SRC_GFX     := src/pm4/gfx11_gfx.c
SRC_PLANNER := src/planner/phx_planner.c

AIR_ROOT    := third_party/air-to-nir
AIR_INCS    := -I$(AIR_ROOT)/include -I$(AIR_ROOT)/src
AIR_PARSE_SRC := $(AIR_ROOT)/src/mtlb_parser.cpp \
                 $(AIR_ROOT)/src/bitcode_reader.cpp \
                 $(AIR_ROOT)/src/air_metadata.cpp

-include ../build-cache/mesa-aco/mesa_aco.mk

ifdef MESA_ACO_BUILD
MESA_ISYS := $(patsubst -I%,-isystem %,$(MESA_ACO_INCLUDES))
COMPILER_FLAGS := $(CXXFLAGS) -DPHX_AIR_TARGET_AMD_ACO -DNM_AIR_HAS_MESA $(MESA_ACO_CFLAGS) $(MESA_ISYS) $(AIR_INCS)
COMPILER_OBJS := $(BUILD_DIR)/mtlb_parser.o \
                 $(BUILD_DIR)/bitcode_reader.o \
                 $(BUILD_DIR)/air_metadata.o \
                 $(BUILD_DIR)/air_to_nir.o \
                 $(BUILD_DIR)/phx_shader_cache.o \
                 $(BUILD_DIR)/phx_aco_pipeline.o \
                 $(BUILD_DIR)/phx_aco_gfx.o \
                 $(BUILD_DIR)/phx_ds_layout.o \
                 $(BUILD_DIR)/phx_color_layout.o
endif

.PHONY: all clean bundle nvmtl-bundle
all: nvmtl-bundle

$(BUILD_DIR):
	@mkdir -p $(BUILD_DIR)

ifdef MESA_ACO_BUILD
$(BUILD_DIR)/mtlb_parser.o: $(AIR_ROOT)/src/mtlb_parser.cpp | $(BUILD_DIR)
	$(CXX) $(COMPILER_FLAGS) -c $< -o $@

$(BUILD_DIR)/bitcode_reader.o: $(AIR_ROOT)/src/bitcode_reader.cpp | $(BUILD_DIR)
	$(CXX) $(COMPILER_FLAGS) -c $< -o $@

$(BUILD_DIR)/air_metadata.o: $(AIR_ROOT)/src/air_metadata.cpp | $(BUILD_DIR)
	$(CXX) $(COMPILER_FLAGS) -c $< -o $@

$(BUILD_DIR)/air_to_nir.o: $(AIR_ROOT)/src/air_to_nir.cpp | $(BUILD_DIR)
	$(CXX) $(COMPILER_FLAGS) -c $< -o $@

$(BUILD_DIR)/phx_shader_cache.o: src/compiler/phx_shader_cache.cpp | $(BUILD_DIR)
	$(CXX) $(CXXFLAGS) -c $< -o $@

$(BUILD_DIR)/phx_aco_pipeline.o: src/compiler/phx_aco_pipeline.cpp | $(BUILD_DIR)
	$(CXX) $(COMPILER_FLAGS) -c $< -o $@

$(BUILD_DIR)/phx_aco_gfx.o: src/compiler/phx_aco_gfx.cpp | $(BUILD_DIR)
	$(CXX) $(COMPILER_FLAGS) -c $< -o $@

$(BUILD_DIR)/phx_ds_layout.o: src/compiler/phx_ds_layout.cpp include/phx_metal/phx_ds_layout.h | $(BUILD_DIR)
	$(CXX) $(COMPILER_FLAGS) -c $< -o $@

$(BUILD_DIR)/phx_color_layout.o: src/compiler/phx_color_layout.cpp include/phx_metal/phx_color_layout.h | $(BUILD_DIR)
	$(CXX) $(COMPILER_FLAGS) -c $< -o $@

$(BUILD_DIR)/phx_va_alloc.o: src/backend/phx_va_alloc.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD_DIR)/phx_transport.o: src/backend/phx_transport.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD_DIR)/phx_slab.o: src/backend/phx_slab.c include/phx_metal/phx_slab.h | $(BUILD_DIR)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD_DIR)/gfx11_pm4.o: src/pm4/gfx11_pm4.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD_DIR)/gfx11_gfx.o: src/pm4/gfx11_gfx.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD_DIR)/phx_planner.o: src/planner/phx_planner.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD_DIR)/PhxMTLDevice.o: src/frontend/PhxMTLDevice.mm src/frontend/PhxMTLInternal.h | $(BUILD_DIR)
	$(CXX) $(OBJCXXFLAGS) -c $< -o $@

$(BUILD_DIR)/PhxMTLResources.o: src/frontend/PhxMTLResources.mm src/frontend/PhxMTLInternal.h | $(BUILD_DIR)
	$(CXX) $(OBJCXXFLAGS) -c $< -o $@

$(BUILD_DIR)/PhxMTLPipeline.o: src/frontend/PhxMTLPipeline.mm src/frontend/PhxMTLInternal.h | $(BUILD_DIR)
	$(CXX) $(OBJCXXFLAGS) $(AIR_INCS) -c $< -o $@

$(BUILD_DIR)/gen_builtin_metallibs: tools/gen_builtin_metallibs.mm | $(BUILD_DIR)
	$(CXX) $(OBJCXXFLAGS) $< $(BUNDLE_FW) -o $@

src/frontend/phx_builtin_blit_metallibs.h: src/frontend/phx_blit_kernels.metal src/frontend/phx_blit_ext_kernels.metal | $(BUILD_DIR)/gen_builtin_metallibs
	./$(BUILD_DIR)/gen_builtin_metallibs src/frontend/phx_blit_kernels.metal src/frontend/phx_blit_ext_kernels.metal $@

$(BUILD_DIR)/PhxMTLCommand.o: src/frontend/PhxMTLCommand.mm src/frontend/PhxMTLInternal.h src/frontend/phx_builtin_blit_metallibs.h | $(BUILD_DIR)
	$(CXX) $(OBJCXXFLAGS) -c $< -o $@

FRONTEND_OBJS := $(BUILD_DIR)/PhxMTLDevice.o \
                 $(BUILD_DIR)/PhxMTLResources.o \
                 $(BUILD_DIR)/PhxMTLPipeline.o \
                 $(BUILD_DIR)/PhxMTLCommand.o

CORE_OBJS     := $(BUILD_DIR)/phx_va_alloc.o \
                 $(BUILD_DIR)/phx_transport.o \
                 $(BUILD_DIR)/phx_slab.o \
                 $(BUILD_DIR)/gfx11_pm4.o \
                 $(BUILD_DIR)/gfx11_gfx.o \
                 $(BUILD_DIR)/phx_planner.o

BUNDLE_DIR    := $(BUILD_DIR)/PhxNativeMTLDriver.bundle
BUNDLE_BIN    := $(BUNDLE_DIR)/Contents/MacOS/PhxNativeMTLDriver
BUNDLE_PLIST  := $(BUNDLE_DIR)/Contents/Info.plist

$(BUNDLE_BIN): $(FRONTEND_OBJS) $(CORE_OBJS) $(COMPILER_OBJS) src/frontend/PhxNativeMTLDriver_Info.plist | $(BUILD_DIR)
	@mkdir -p $(BUNDLE_DIR)/Contents/MacOS
	$(CXX) -bundle -arch x86_64 -mmacosx-version-min=15.0 -fobjc-arc \
		-Wl,-exported_symbol,_OBJC_CLASS_\$$_PhxMTLDevice \
		-Wl,-exported_symbol,_OBJC_METACLASS_\$$_PhxMTLDevice \
		$(FRONTEND_OBJS) $(CORE_OBJS) $(COMPILER_OBJS) \
		$(MESA_ACO_LIBS) $(BUNDLE_FW) -o $@
	cp src/frontend/PhxNativeMTLDriver_Info.plist $(BUNDLE_PLIST)
	codesign --force --sign - $(BUNDLE_DIR)
	codesign --verify --strict $(BUNDLE_DIR)

$(BUILD_DIR)/PhxNVMTLAlias.o: src/frontend/PhxNVMTLAlias.mm src/frontend/PhxMTLInternal.h | $(BUILD_DIR)
	$(CXX) $(OBJCXXFLAGS) -c $< -o $@

NVMTL_BUNDLE_DIR   := $(BUILD_DIR)/NVMTLDriver.bundle
NVMTL_BUNDLE_BIN   := $(NVMTL_BUNDLE_DIR)/Contents/MacOS/NVMTLDriver
NVMTL_BUNDLE_PLIST := $(NVMTL_BUNDLE_DIR)/Contents/Info.plist

$(NVMTL_BUNDLE_BIN): $(FRONTEND_OBJS) $(BUILD_DIR)/PhxNVMTLAlias.o $(CORE_OBJS) $(COMPILER_OBJS) src/frontend/PhxNVMTLDriver_Info.plist | $(BUILD_DIR)
	@mkdir -p $(NVMTL_BUNDLE_DIR)/Contents/MacOS
	$(CXX) -bundle -arch x86_64 -mmacosx-version-min=15.0 -fobjc-arc \
		-Wl,-exported_symbol,_OBJC_CLASS_\$$_NVMTLDevice \
		-Wl,-exported_symbol,_OBJC_METACLASS_\$$_NVMTLDevice \
		$(FRONTEND_OBJS) $(BUILD_DIR)/PhxNVMTLAlias.o $(CORE_OBJS) $(COMPILER_OBJS) \
		$(MESA_ACO_LIBS) $(BUNDLE_FW) -o $@
	cp src/frontend/PhxNVMTLDriver_Info.plist $(NVMTL_BUNDLE_PLIST)
	codesign --force --sign - $(NVMTL_BUNDLE_DIR)
	codesign --verify --strict $(NVMTL_BUNDLE_DIR)

bundle: $(BUNDLE_BIN)

nvmtl-bundle: $(NVMTL_BUNDLE_BIN)

endif

clean:
	rm -rf $(BUILD_DIR)

-include $(wildcard $(BUILD_DIR)/*.d)
