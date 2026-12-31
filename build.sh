#!/bin/sh
# Builds the WebAssembly, runs blood test, and checks the compiler version.
# Needs Blood, clang and wasm-ld. Set BLOOD_CC and BLOOD_WASM_LD if they are not on PATH.
set -e
cd "$(dirname "$0")"

BLOOD_VERSION="0.0.28"
export PATH="$HOME/.blood/bin:$PATH"
export BLOOD_CC="${BLOOD_CC:-$(command -v clang)}"
export BLOOD_WASM_LD="${BLOOD_WASM_LD:-$(command -v wasm-ld)}"

have=$(blood --version | awk '{print $2}')
if [ "$have" != "$BLOOD_VERSION" ]; then
    echo "This build needs Blood $BLOOD_VERSION, but found $have." >&2
    echo "Install it with: blood toolchain install $BLOOD_VERSION && blood toolchain default $BLOOD_VERSION" >&2
    exit 1
fi

python3 tools/compile_place.py
if [ "${1:-}" = "--quick" ]; then
    echo "Quick build: tests and checks skipped"
else
    blood test
    blood check
    blood lint
fi
mkdir -p web
# Only the WebAssembly linker allows undefined symbols: the browser supplies WebGL.
# Native tests of the client link without this flag.
link_dir=$(mktemp -d "${TMPDIR:-/tmp}/tales-forge-link.XXXXXX")
trap 'rm -rf "$link_dir"' EXIT
trap 'exit 1' HUP INT TERM
export BLOOD_BROWSER_WASM_LD="$BLOOD_WASM_LD"
cat > "$link_dir/wasm-ld" <<'EOF'
#!/bin/sh
exec "$BLOOD_BROWSER_WASM_LD" --allow-undefined "$@"
EOF
chmod +x "$link_dir/wasm-ld"
BLOOD_WASM_LD="$link_dir/wasm-ld" blood build client --target wasm32-unknown-unknown --emit cdylib --release -o web/client.wasm
echo "Built web/client.wasm with Blood $have"
