#!/usr/bin/env bash
#
# Fetch the canonical .proto files from sophis-network/Sophis and
# compile them into Python stubs under src/sophis_grpc/_generated/.
#
# Environment variables:
#   SOPHIS_RELEASE  Branch, tag, or commit to fetch from (default: main).
#                   Pin to a specific tag for reproducible builds.
#   SOPHIS_REPO     Upstream repo URL (default: https://github.com/sophis-network/Sophis).
#
# Output: src/sophis_grpc/_generated/*.py

set -euo pipefail

SOPHIS_REPO="${SOPHIS_REPO:-https://github.com/sophis-network/Sophis}"
SOPHIS_RELEASE="${SOPHIS_RELEASE:-main}"

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
GEN_DIR="${REPO_ROOT}/src/sophis_grpc/_generated"
PROTO_TMP="$(mktemp -d)"

cleanup() {
    rm -rf "${PROTO_TMP}"
}
trap cleanup EXIT

echo "==> Fetching .proto files from ${SOPHIS_REPO}@${SOPHIS_RELEASE}"

# Use a sparse-checkout to grab only the proto directory
(
    cd "${PROTO_TMP}"
    git init --quiet
    git remote add origin "${SOPHIS_REPO}"
    git config core.sparseCheckout true
    echo "rpc/grpc/core/proto/*" > .git/info/sparse-checkout
    git fetch --depth 1 --quiet origin "${SOPHIS_RELEASE}"
    git checkout --quiet FETCH_HEAD
)

PROTO_SRC="${PROTO_TMP}/rpc/grpc/core/proto"
if [[ ! -d "${PROTO_SRC}" ]]; then
    echo "ERROR: expected ${PROTO_SRC} to exist after sparse checkout" >&2
    exit 1
fi

echo "==> Compiling .proto files to Python stubs"

mkdir -p "${GEN_DIR}"

# Ensure the generated directory is a Python package
touch "${GEN_DIR}/__init__.py"

# Compile every .proto file in the source directory
python -m grpc_tools.protoc \
    --proto_path="${PROTO_SRC}" \
    --python_out="${GEN_DIR}" \
    --grpc_python_out="${GEN_DIR}" \
    "${PROTO_SRC}"/*.proto

# Generated *_pb2_grpc.py files import their *_pb2 counterpart by bare name
# (e.g., `import messages_pb2 as ...`), which breaks under the package layout.
# Patch the imports to be package-relative.
for f in "${GEN_DIR}"/*_pb2_grpc.py; do
    if [[ -f "$f" ]]; then
        sed -i.bak -E 's/^import ([a-zA-Z_]+_pb2)/from . import \1/' "$f"
        rm -f "${f}.bak"
    fi
done

echo "==> Done. Generated files in ${GEN_DIR}"
ls -1 "${GEN_DIR}"
