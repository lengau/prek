#!/bin/bash
# Tests for the prek snap.

set -e -o pipefail

echo -e "::group::\e[32mBASIC\e[0m: CLI smoke tests"
prek --version
prek --help >/dev/null
prek cache dir >/dev/null
prek.pre-commit --version
echo -e "::endgroup::"

tmpdir="$(mktemp -d -p "$PWD")"
trap 'rm -rf "$tmpdir"' EXIT

cd "$tmpdir"
git init -q

echo -e "::group::\e[32mBASIC\e[0m: Config and validation"
prek sample-config --file .pre-commit-config.yaml
test -s .pre-commit-config.yaml
prek validate-config .pre-commit-config.yaml
echo -e "::endgroup::"

echo -e "::group::\e[32mBASIC\e[0m: Hook install and local run"
cat <<'YAML' > .pre-commit-config.yaml
repos:
  - repo: local
    hooks:
      - id: smoke-check
        name: smoke-check
        entry: echo "prek hook ran"
        language: system
        pass_filenames: false
YAML
git config user.name "Test User"
git config user.email "test@example.com"
git add .pre-commit-config.yaml
prek install
test -x .git/hooks/pre-commit
prek run --all-files
echo -e "::endgroup::"
