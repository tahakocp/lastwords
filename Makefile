CC      ?= cc
CFLAGS  ?= -std=c99 -O2 -Wall -Wextra -Wpedantic -Werror
BUILD   := build

.PHONY: test test-asan qemu freertos riscv armv8m rust rust-qemu size footprint count cross clean

CROSS_CPUS := cortex-m0plus cortex-m3 cortex-m4 cortex-m7 cortex-m23 cortex-m33 cortex-m55

test:
	@mkdir -p $(BUILD)
	@for n in 256 1024 4096; do \
	  $(CC) $(CFLAGS) -DLW_TEST_HOOK -DLW_RING_SIZE=$$n -Isrc -o $(BUILD)/test_$$n tests/test_host.c src/lastwords.c || exit 1; \
	  $(BUILD)/test_$$n || exit 1; \
	done
	@$(CC) $(CFLAGS) -DLW_TEST_HOOK -Isrc -o $(BUILD)/test_crash tests/test_crash.c src/lastwords.c
	@$(BUILD)/test_crash
	@$(CC) $(CFLAGS) -DLW_TEST_HOOK -DLW_NO_DEDUP -Isrc -o $(BUILD)/test_crash_nodedup tests/test_crash.c src/lastwords.c
	@$(BUILD)/test_crash_nodedup | head -1
	@python3 tests/test_decode.py $(BUILD)

test-asan:
	@mkdir -p $(BUILD)
	$(CC) -std=c99 -O1 -g -fsanitize=address,undefined -fno-sanitize-recover -DLW_TEST_HOOK -Isrc \
	  -o $(BUILD)/test_asan tests/test_host.c src/lastwords.c
	$(BUILD)/test_asan 2000
	$(CC) -std=c99 -O1 -g -fsanitize=address,undefined -fno-sanitize-recover -DLW_TEST_HOOK -Isrc \
	  -o $(BUILD)/test_crash_asan tests/test_crash.c src/lastwords.c
	$(BUILD)/test_crash_asan

qemu:
	$(MAKE) -C examples/qemu run-all

# Fault from a FreeRTOS task running on PSP, under QEMU mps2-an385.
freertos:
	$(MAKE) -C examples/freertos run

# RV32 machine-mode trap capture on QEMU virt (needs riscv-none-elf-gcc).
riscv:
	$(MAKE) -C examples/riscv run
	@$(MAKE) -s -C examples/riscv footprint count

# TrustZone Cortex-M55 on QEMU mps3-an547, Secure image with a Non-secure call.
armv8m:
	$(MAKE) -C examples/armv8m run

# Rust binding: host test against the C twin and lwdecode.py.
rust:
	cd rust && cargo test --features test-hook -- --nocapture

# Rust demo on QEMU mps2-an385 (needs the thumbv7m-none-eabi target,
# arm-none-eabi-gcc and qemu-system-arm).
RUST_ELF := rust/qemu/target/thumbv7m-none-eabi/release/lastwords-qemu-demo
rust-qemu:
	cd rust/qemu && cargo build --release
	@mkdir -p $(BUILD) && rm -f $(BUILD)/run-rust.log
	timeout 60 qemu-system-arm -machine mps2-an385 -nographic -monitor none -serial none \
	  -chardev file,id=out,path=$(BUILD)/run-rust.log \
	  -semihosting-config enable=on,target=native,chardev=out -kernel $(RUST_ELF)
	python3 tools/lwsym.py $(RUST_ELF) $(BUILD)/run-rust.log > $(BUILD)/run-rust.txt
	@cat $(BUILD)/run-rust.txt
	python3 tests/check_export.py $(BUILD)/run-rust.log
	python3 tests/check_rust_qemu.py $(BUILD)/run-rust.txt
	@arm-none-eabi-size $(RUST_ELF)

# Compile-only check for cores QEMU's free machines do not cover.
cross:
	@for c in $(CROSS_CPUS); do \
	  arm-none-eabi-gcc -mcpu=$$c -mthumb -Os -std=c99 -Wall -Wextra -Wpedantic -Werror \
	    -c src/lastwords.c -o /dev/null || exit 1; echo "$$c ok"; \
	done

size:
	$(MAKE) -C examples/qemu size

footprint count:
	@$(MAKE) -s -C examples/qemu $@

clean:
	rm -rf $(BUILD)
	$(MAKE) -C examples/qemu clean
	$(MAKE) -C examples/freertos clean
	$(MAKE) -C examples/riscv clean
	$(MAKE) -C examples/armv8m clean
