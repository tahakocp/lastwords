CROSS         ?= arm-none-eabi-
CC            := $(CROSS)gcc
QEMU          ?= qemu-system-arm
BUILD         := build
FREERTOS_REF  := 0adc196d4bd52a2d91102b525b0aafc1e14a2386
FREERTOS_DIR  := $(BUILD)/FreeRTOS-Kernel
FREERTOS_URL  := https://github.com/FreeRTOS/FreeRTOS-Kernel.git
PORT          := $(FREERTOS_DIR)/portable/GCC/ARM_CM3
SRC           := main.c startup.c ../../src/lastwords.c \
                 $(FREERTOS_DIR)/tasks.c $(FREERTOS_DIR)/list.c $(FREERTOS_DIR)/queue.c \
                 $(PORT)/port.c $(FREERTOS_DIR)/portable/MemMang/heap_4.c
CFLAGS        := -mcpu=cortex-m3 -mthumb -std=c99 -Os -g -Wall -Wextra -Werror \
                 -ffunction-sections -fdata-sections -fno-builtin \
                 -I. -I../../src -I$(FREERTOS_DIR)/include -I$(PORT) \
                 -DLW_RING_SIZE=2048 -DLW_NO_PRINTF
LDFLAGS       := -T link.ld -nostdlib -Wl,--gc-sections -Wl,-Map=$(BUILD)/demo.map -lgcc
ELF           := $(BUILD)/demo.elf

.PHONY: run clean

$(FREERTOS_DIR)/tasks.c:
	@mkdir -p $(BUILD)
	git clone --filter=blob:none --no-checkout $(FREERTOS_URL) $(FREERTOS_DIR)
	git -C $(FREERTOS_DIR) checkout --detach $(FREERTOS_REF)

$(ELF): $(FREERTOS_DIR)/tasks.c main.c startup.c link.ld FreeRTOSConfig.h ../../src/lastwords.c
	$(CC) $(CFLAGS) $(LDFLAGS) -o $@ $(SRC)

run: $(ELF)
	rm -f $(BUILD)/run.log $(BUILD)/run.txt
	timeout 60 $(QEMU) -machine mps2-an385 -nographic -monitor none -serial none \
	  -chardev file,id=out,path=$(BUILD)/run.log \
	  -semihosting-config enable=on,target=native,chardev=out -kernel $(ELF)
	python3 ../../tools/lwsym.py $(ELF) $(BUILD)/run.log > $(BUILD)/run.txt
	@cat $(BUILD)/run.txt
	python3 ../../tests/check_freertos.py $(BUILD)/run.txt $(ELF)

clean:
	rm -rf $(BUILD)
