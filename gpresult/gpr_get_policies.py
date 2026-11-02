def get_policies(manager, obj=None, cmd=None, cmd_arg=None, username=None):
    if obj != "machine":
        statuses = manager.get_users_session_status()
        has_user = username is not None and any(
            status.get_username() == username for status in statuses or []
        )
        if not has_user:
            if obj == "user":
                return [], []
            obj = "machine"

    if cmd == "guid":
        if obj == "machine":
            _, machine_gpos = manager.get_gpos_by_guid(cmd_arg)
            return [], machine_gpos or []
        user_gpos, machine_gpos = manager.get_gpos_by_guid_for_user(username, cmd_arg)
    elif cmd == "name":
        if obj == "machine":
            _, machine_gpos = manager.get_gpos_by_name(cmd_arg)
            return [], machine_gpos or []
        user_gpos, machine_gpos = manager.get_gpos_by_name_for_user(username, cmd_arg)
    elif obj == "machine":
        return [], manager.get_machine_gpos() or []
    elif obj == "user":
        return manager.get_user_gpos_for_user(username) or [], []
    else:
        user_gpos, machine_gpos = manager.get_all_gpos_for_user(username)

    return user_gpos or [], [] if obj == "user" else machine_gpos or []
