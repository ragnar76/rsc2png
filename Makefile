# rsc2png build. Output goes to build/.
CC      ?= gcc
SRC     := $(wildcard src/*.c)
CFLAGS  ?=
CFLAGS  += -std=c99 -Wall -Wextra -Wpedantic -Werror $(shell pkg-config --cflags libpng)
LDLIBS  := $(shell pkg-config --libs libpng)
SANFLAGS := -fsanitize=address,undefined -fno-omit-frame-pointer -g

.PHONY: all san test clean

all: build/rsc2png

build/rsc2png: $(SRC) $(wildcard src/*.h)
	@if [ -z "$(SRC)" ]; then echo "no sources in src/ yet" >&2; exit 1; fi
	@mkdir -p build
	$(CC) $(CFLAGS) $(SRC) -o $@ $(LDLIBS)

san: build/rsc2png-san

build/rsc2png-san: $(SRC) $(wildcard src/*.h)
	@if [ -z "$(SRC)" ]; then echo "no sources in src/ yet" >&2; exit 1; fi
	@mkdir -p build
	$(CC) $(CFLAGS) $(SANFLAGS) $(SRC) -o $@ $(LDLIBS)

test: all san
	python3 -I tests/run_tests.py

clean:
	rm -rf build
