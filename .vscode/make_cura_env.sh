#!/usr/bin/env bash
# Turns the conan run environment (build/generators/*.sh) into .env files that VS Code can load.
#   .vscode/cura.env       - environment as conan set it up
#   .vscode/cura-felix.env - same, but without the materials of the fdm_materials package, so only the
#                            FELIX materials in resources/materials are loaded (like in the installed app)
# Run again after every `conan install`; the launch configurations in launch.json do this automatically.
set -e
cd "$(dirname "$0")/.."

source build/generators/conanrun.sh > /dev/null
source build/generators/virtual_python_env.sh > /dev/null

vars='CURA_RESOURCES|CURA_ENGINE_SEARCH_PATH|PYTHONPATH|LD_LIBRARY_PATH|PATH|GRPC_DEFAULT_SSL_ROOTS_FILE_PATH|OPENSSL_MODULES|VIRTUAL_ENV'
env | grep -E "^($vars)=" > .vscode/cura.env

felix_resources=$(tr ':' '\n' <<< "$CURA_RESOURCES" | grep -v '/fdm_m' | grep -v '^$' | paste -sd ':' -)
grep -v '^CURA_RESOURCES=' .vscode/cura.env > .vscode/cura-felix.env
echo "CURA_RESOURCES=$felix_resources" >> .vscode/cura-felix.env
