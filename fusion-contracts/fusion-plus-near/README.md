# Fusion + NEAR

## Building the contracts

From the workspace root (`fusion-plus-near/`):

```bash
# 1. Compile the destination escrow contract to WASM (release)
cargo build -p escrow --target wasm32-unknown-unknown --release

# 2. Compile the resolver contract (this automatically rebuilds escrow.wasm via build.rs)
cargo build -p resolver --target wasm32-unknown-unknown --release
```

The artifacts will be placed under `target/wasm32-unknown-unknown/release/*.wasm`.

If you run `cargo build -p resolver` first, the `build.rs` will internally execute the step (1)

---

## Running the test-suite

```bash
# Unit + integration tests for both crates
cargo test -p escrow
cargo test -p resolver
