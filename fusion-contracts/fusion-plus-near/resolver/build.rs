use std::io::Result;
use std::process::Command;

fn main() -> Result<()> {
    println!("cargo:rerun-if-changed=../escrow");
    let status = Command::new("cargo")
        .args([
            "build",
            "-p",
            "escrow",
            "--target",
            "wasm32-unknown-unknown",
            "--release",
            "--quiet",
        ])
        .env("CARGO_TARGET_DIR", "../escrow/wasm-build") // separate dir to prevent file-lock contention
        .status()?;
    assert!(status.success(), "Failed to build escrow WASM");

    // Copy the produced WASM into OUT_DIR so it can be embedded via include_bytes!
    let out_dir = std::env::var("OUT_DIR").unwrap();
    std::fs::create_dir_all(&out_dir)?;
    use std::path::PathBuf;
    let wasm_path: PathBuf = [
        "..",
        "escrow",
        "wasm-build",
        "wasm32-unknown-unknown",
        "release",
        "escrow.wasm",
    ]
    .iter()
    .collect();
    std::fs::copy(
        wasm_path,
        std::path::Path::new(&out_dir).join("escrow.wasm"),
    )?;
    Ok(())
}
