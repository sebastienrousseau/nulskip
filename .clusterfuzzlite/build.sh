#!/bin/bash -eu
cp -r src/nulskip fuzz/
compile_python_fuzzer fuzz/fuzz_read.py --paths fuzz
zip -q -j "$OUT/fuzz_read_seed_corpus.zip" fuzz/corpus/*
