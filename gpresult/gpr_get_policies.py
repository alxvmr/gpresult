import sys

import gi

gi.require_version("Alterator", "1.0")

from gi.repository import Alterator  # noqa: E402

TIMEOUT = -1


def _check(lib, status, exit_code):
    if status != 0:
        print(lib.get_last_error(), file=sys.stderr)
        sys.exit(1)
    if exit_code != 0:
        print(f"Backend exited with code {exit_code}", file=sys.stderr)
        sys.exit(1)


def _tag_scope(gpos, scope):
    for gpo in gpos:
        gpo.scope = scope
    return gpos


def _get_user_gpos(manager, lib):
    status, gpos, exit_code = manager.get_user_gpos(TIMEOUT)
    _check(lib, status, exit_code)
    return _tag_scope(gpos or [], "user")


def _get_machine_gpos(manager, lib):
    status, gpos, exit_code = manager.get_machine_gpos(TIMEOUT)
    _check(lib, status, exit_code)
    return _tag_scope(gpos or [], "machine")


def _get_all_gpos(manager, lib):
    status, user_gpos, machine_gpos, exit_code = manager.get_all_gpos(TIMEOUT)
    _check(lib, status, exit_code)
    return _tag_scope(user_gpos or [], "user") + _tag_scope(
        machine_gpos or [], "machine"
    )


def _get_gpos_by(manager, lib, cmd, cmd_arg):
    if cmd == "guid":
        status, user_gpos, machine_gpos, exit_code = manager.get_gpos_by_guid(
            TIMEOUT, cmd_arg
        )
    else:
        status, user_gpos, machine_gpos, exit_code = manager.get_gpos_by_name(
            TIMEOUT, cmd_arg
        )
    _check(lib, status, exit_code)
    return _tag_scope(user_gpos or [], "user") + _tag_scope(
        machine_gpos or [], "machine"
    )


def _filter_by(gpos, cmd, cmd_arg):
    # Single/double quotes are an executor argv workaround on the D-Bus
    # lookup path; here they would compare as literal name characters.
    cmd_arg = cmd_arg.strip("'\"")
    if cmd == "guid":
        return [gpo for gpo in gpos if gpo.get_guid() == cmd_arg]
    return [gpo for gpo in gpos if gpo.get_name() == cmd_arg]


def get_policies(obj=None, cmd=None, cmd_arg=None):
    lib = Alterator.Glib.new()
    connection = Alterator.DBusConnection.new_local()
    if not lib.init_sync(connection):
        sys.exit("Failed to initialize libalterator-glib")

    manager = lib.get_gpresult_manager()
    if manager is None:
        sys.exit("Failed to get GPResult manager")

    if cmd in ("guid", "name"):
        if obj == "user":
            return _filter_by(_get_user_gpos(manager, lib), cmd, cmd_arg)
        if obj == "machine":
            return _filter_by(_get_machine_gpos(manager, lib), cmd, cmd_arg)
        return _get_gpos_by(manager, lib, cmd, cmd_arg)

    if obj == "user":
        return _get_user_gpos(manager, lib)
    if obj == "machine":
        return _get_machine_gpos(manager, lib)
    return _get_all_gpos(manager, lib)
