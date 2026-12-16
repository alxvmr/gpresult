import sys

from gi.repository import GLib


def _update_policies(manager, obj, username):
    # Older managers populate the cache on construction and only support update().
    if not manager.update.get_arguments():
        return

    scopes = (obj,) if obj is not None else ("machine", "user")
    failures = []
    for scope in scopes:
        try:
            if scope == "machine":
                manager.update(scope="machine")
            elif username is not None:
                manager.update(username)
        except GLib.Error as error:
            failures.append(error)

    if len(failures) == len(scopes):
        raise failures[0]
    for error in failures:
        print(f"gpresult: {error.message}", file=sys.stderr)


def get_policies(manager, obj=None, cmd=None, cmd_arg=None, username=None):
    _update_policies(manager, obj, username)

    user_gpos = []
    if obj != "machine":
        statuses = manager.get_users_session_status()
        has_user = username is not None and any(
            status.get_username() == username for status in statuses or []
        )
        if not has_user:
            # Distinguish missing policy data from an empty filter result.
            user_gpos = None
            if obj == "user":
                return user_gpos, []
            obj = "machine"

    if cmd == "guid":
        if obj == "machine":
            _, machine_gpos = manager.get_gpos_by_guid(cmd_arg)
            return user_gpos, machine_gpos or []
        user_gpos, machine_gpos = manager.get_gpos_by_guid_for_user(username, cmd_arg)
    elif cmd == "name":
        if obj == "machine":
            _, machine_gpos = manager.get_gpos_by_name(cmd_arg)
            return user_gpos, machine_gpos or []
        user_gpos, machine_gpos = manager.get_gpos_by_name_for_user(username, cmd_arg)
    elif obj == "machine":
        return user_gpos, manager.get_machine_gpos() or []
    elif obj == "user":
        return manager.get_user_gpos_for_user(username) or [], []
    else:
        user_gpos, machine_gpos = manager.get_all_gpos_for_user(username)

    return user_gpos or [], [] if obj == "user" else machine_gpos or []
