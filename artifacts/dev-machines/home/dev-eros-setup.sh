# Per-host shell setup for dev-eros (a dev pool member), sourced by
# jibin.bashrc.positron.dev. Another pool member needs a copy of this file
# under its own name, dev-<name>-setup.sh.
# podman on the pool must not use the shared ~/.config/containers/storage.conf
# (that one is alpha's, fuse-overlayfs at /usr/bin). claude-box exports the
# same variable itself; this makes plain podman commands work in shells.
export CONTAINERS_STORAGE_CONF="$HOME/.config/containers/storage-devpool.conf"

# Ask once per interactive login shell whether to start the container and
# herdr. The question is deferred to just before the first prompt via
# PROMPT_COMMAND, so every startup file (and PATH) is complete before the
# user can press Ctrl-C (same logic as ~/agentsrv-setup.sh).
if [[ $- == *i* && -t 0 && ${_HERDR_ASK_PID:-} != "$$" ]] && shopt -q login_shell; then
    _HERDR_ASK_PID=$$
    _herdr_ask() {
        # Disarm first so a Ctrl-C inside read cannot re-trigger the question.
        PROMPT_COMMAND=${PROMPT_COMMAND//_herdr_ask;/}
        PROMPT_COMMAND=${PROMPT_COMMAND//_herdr_ask/}
        unset -f _herdr_ask
        local reply
        read -r -p 'run claude-dev to start container and start herdr? Y/* ' reply || return 0
        if [[ $reply == [yY] ]]; then
            # podman exec starts with no SHELL in the environment, and bash
            # does not export the one it sets. herdr opens panes with $SHELL
            # and falls back to /bin/sh (dash), so pass bash explicitly.
            "$HOME/claude-container/claude-box" start && podman exec -it -e IS_SANDBOX=1 -e SHELL=/bin/bash -w /home/jhan claude-dev bash -lic 'herdr --session "$(hostname)"; exec bash -l'
        fi
        return 0
    }
    PROMPT_COMMAND="_herdr_ask${PROMPT_COMMAND:+;$PROMPT_COMMAND}"
fi
