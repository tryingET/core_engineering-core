#!/usr/bin/env bash
# Run one command with an already-provisioned local toolchain. No install or login-shell edits.
set -euo pipefail
bad() { printf 'release toolchain setup: %s\n' "$*" >&2; exit 2; }
(( $# )) || bad 'usage: scripts/with-release-toolchains.sh COMMAND [ARG ...] (see docs/releases/release-workflow.md)'
for var in EC_GO_ROOT EC_OTP_ROOT EC_ELIXIR_ROOT EC_SBCL_ROOT SBCL_HOME JAVA_HOME; do
  value=${!var:-}
  [[ $value == /* && $value != *:* && -d $value ]] || bad "set $var to an existing absolute directory without ':'"
done
for tool in "$EC_GO_ROOT"/bin/{go,gofmt} "$EC_OTP_ROOT"/bin/erl "$EC_ELIXIR_ROOT"/bin/{elixir,mix} "$EC_SBCL_ROOT"/bin/sbcl "$JAVA_HOME"/bin/{java,javac}; do
  [[ -f $tool && -x $tool ]] || bad "missing executable: $tool"
done
[[ -r $SBCL_HOME/sbcl.core ]] || bad "missing $SBCL_HOME/sbcl.core"
unset GOROOT # let the selected binary resolve its own distribution
export GOTOOLCHAIN=local
export PATH="$JAVA_HOME/bin:$EC_SBCL_ROOT/bin:$EC_ELIXIR_ROOT/bin:$EC_OTP_ROOT/bin:$EC_GO_ROOT/bin:$PATH"
# Reject an accidental cross-distribution collision, not just a missing tool.
for pair in "$JAVA_HOME:java" "$JAVA_HOME:javac" "$EC_SBCL_ROOT:sbcl" "$EC_ELIXIR_ROOT:elixir" "$EC_ELIXIR_ROOT:mix" "$EC_OTP_ROOT:erl" "$EC_GO_ROOT:go" "$EC_GO_ROOT:gofmt"; do
  cmd=${pair##*:}; expected=${pair%:*}/bin/$cmd
  [[ $(type -P "$cmd") -ef $expected ]] || bad "$cmd does not resolve to $expected"
done
exec "$@"
