# Per-host shell setup for the claude-dev container on dev-eros (hostname
# claude-dev-eros), sourced by jibin.bashrc.positron.dev. Keep it POSIX: the
# login path may run under dash.
#
# Codex in this container gets its own command link, kept inside the Codex
# home of this container. The shared link ~/.local/bin/codex points into the
# Codex home of the agentsrv container and must stay that way. The Codex
# install script writes its link into CODEX_INSTALL_DIR when that is set, and
# it edits ~/.bashrc when that folder is not on PATH. So both are set here.
export CODEX_INSTALL_DIR="$HOME/codex-home-claude-dev-eros/bin"
case ":$PATH:" in
    *":$CODEX_INSTALL_DIR:"*) ;;
    *) export PATH="$CODEX_INSTALL_DIR:$PATH" ;;
esac

# Load the agent CPU guard for commands that Codex runs in its sandbox.
# The guard is normally read through BASH_ENV. Inside the Codex sandbox bash
# skips BASH_ENV: the sandbox answers the socket check that bash runs on its
# standard input with EPERM, bash then acts as if a remote shell daemon
# started it, and it reads ~/.bashrc only (measured 2026-11-27, Codex 0.172.0,
# bash 5.1.16). This file is read on that path. The test below is true only
# in a shell that an agent started and that the guard has not pinned yet.
if [ "${BASH_ENV:-}" = "$HOME/.config/agent-cpu-guard/guard.sh" ] &&
   [ -z "${AGENT_CPU_GUARD:-}" ] && [ -r "$BASH_ENV" ]; then
    . "$BASH_ENV"
fi
