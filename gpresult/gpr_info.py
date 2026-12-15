import gettext
import json

import gi

gi.require_version("Alterator", "1.0")

from gi.repository import Alterator  # noqa: E402

gettext.bindtextdomain("gpresult", None)
gettext.textdomain("gpresult")
_ = gettext.gettext

_ACTION_LABELS = {
    Alterator.GPOAction.CREATE: "C",
    Alterator.GPOAction.REPLACE: "R",
    Alterator.GPOAction.UPDATE: "U",
    Alterator.GPOAction.DELETE: "D",
}


def _action_label(pref):
    return _ACTION_LABELS.get(pref.get_action())


def _format_filters(pref):
    raw = pref.get_filters()
    if not raw:
        return None

    try:
        filters = json.loads(raw)
    except (TypeError, ValueError):
        return None

    if not filters:
        return None

    lines = []
    for f in filters:
        if isinstance(f, dict):
            for filter_type, attrs in f.items():
                lines.append(_("Filter type") + ": " + filter_type)
                if isinstance(attrs, dict):
                    for key, val in attrs.items():
                        lines.append("  " + _(key.capitalize()) + ": " + str(val))
    return "\n".join(lines) if lines else None


def _common_tail(pref):
    return [
        [_("Disabled"), pref.get_disabled()],
        [_("Remove policy"), pref.get_remove_policy()],
    ]


def _folder_info_list(pref):
    return [
        [_("Type"), _("Folder")],
        [_("Path"), pref.props.path],
        [_("Action"), _action_label(pref)],
        [_("Delete folder"), pref.props.delete_folder],
        [_("Delete subfolder"), pref.get_delete_sub_folders()],
        [_("Delete files"), pref.props.delete_files],
        [_("Hidden folder"), pref.props.hidden_folder],
        *_common_tail(pref),
    ]


def _drive_info_list(pref):
    return [
        [_("Type"), _("Drive map")],
        [_("Login"), pref.props.login],
        [_("Password"), pref.props.password],
        [_("Direction"), pref.props.dir],
        [_("Path"), pref.props.path],
        [_("Action"), _action_label(pref)],
        [_("This drive"), pref.props.this_drive],
        [_("All drives"), pref.props.all_drives],
        [_("Label"), pref.props.label],
        [_("Persistent"), pref.props.persistent],
        [_("Use letter"), str(pref.props.use_letter)],
        *_common_tail(pref),
    ]


def _envvar_info_list(pref):
    return [
        [_("Type"), _("Environment variables")],
        [_("Name"), pref.props.name],
        [_("Value"), pref.props.value],
        [_("Action"), _action_label(pref)],
        *_common_tail(pref),
    ]


def _file_info_list(pref):
    return [
        [_("Type"), _("File")],
        [_("From path"), pref.props.from_path],
        [_("Source"), pref.props.source],
        [_("Action"), _action_label(pref)],
        [_("Target path"), pref.props.target_path],
        [_("Read only"), pref.props.read_only],
        [_("Archive"), pref.props.archive],
        [_("Hidden"), pref.props.hidden],
        [_("Suppress"), pref.props.suppress],
        [_("Executable"), pref.props.executable],
        *_common_tail(pref),
    ]


def _inifile_info_list(pref):
    return [
        [_("Type"), _("Inifile")],
        [_("Path"), pref.props.path],
        [_("Section"), pref.props.section],
        [_("Property"), pref.props.property],
        [_("Value"), pref.props.value],
        [_("Action"), _action_label(pref)],
        *_common_tail(pref),
    ]


def _networkshare_info_list(pref):
    return [
        [_("Type"), _("Network share")],
        [_("Name"), pref.props.name],
        [_("Action"), _action_label(pref)],
        [_("Path"), pref.props.path],
        [_("All regular"), pref.props.all_regular],
        [_("Abe"), pref.props.abe],
        [_("Limit users"), pref.props.limit_users],
        [_("Comment"), pref.props.comment],
        *_common_tail(pref),
    ]


def _shortcut_info_list(pref):
    return [
        [_("Type"), _("Shortcut")],
        [_("Destination"), pref.props.dest],
        [_("Path"), pref.props.path],
        [_("Expanded path"), pref.props.expanded_path],
        [_("Arguments"), pref.props.arguments],
        [_("Name"), pref.props.name],
        [_("Action"), _action_label(pref)],
        [_("Changed"), pref.get_changed()],
        [_("Icon"), pref.props.icon],
        [_("Comment"), pref.props.comment],
        [_("Perfom action in user context"), pref.props.is_in_user_context],
        [_("Link type"), pref.props.shortcut_type],
        [_("Desktop file template"), pref.props.desktop_file_template],
        *_common_tail(pref),
    ]


def _script_info_list(pref):
    number = pref.props.number
    if number == Alterator.GPO_PREFERENCE_NUMBER_UNSET:
        number = None

    return [
        [_("Type"), _("Script")],
        [_("Event"), pref.props.script_action],
        [_("Path"), pref.props.path],
        [_("Arguments"), pref.props.arguments],
        [_("Execution order"), number],
    ]


_CATEGORY_RENDERERS = {
    Alterator.GPOPreferenceType.FOLDERS: _folder_info_list,
    Alterator.GPOPreferenceType.DRIVES: _drive_info_list,
    Alterator.GPOPreferenceType.ENVIRONMENTVARIABLES: _envvar_info_list,
    Alterator.GPOPreferenceType.FILES: _file_info_list,
    Alterator.GPOPreferenceType.INIFILES: _inifile_info_list,
    Alterator.GPOPreferenceType.NETWORKSHARES: _networkshare_info_list,
    Alterator.GPOPreferenceType.SHORTCUTS: _shortcut_info_list,
}

if hasattr(Alterator.GPOPreferenceType, "SCRIPTS"):
    _CATEGORY_RENDERERS[Alterator.GPOPreferenceType.SCRIPTS] = _script_info_list


def preference_info_list(pref, with_previous=False, with_lifecycle=False):
    renderer = _CATEGORY_RENDERERS.get(pref.get_category())
    if renderer is None:
        return None

    def rows_for(item):
        rows = renderer(item)
        if with_lifecycle and renderer is not _script_info_list:
            rows.extend(preference_lifecycle_info_list(item))
        return rows

    rows = rows_for(pref)
    if with_previous and hasattr(pref, "get_previous"):
        previous = pref.get_previous()
        if previous is None:
            for row in rows:
                row.append(None)
        else:
            for row, (_, value) in zip(rows, rows_for(previous)):
                row.append(value)

    return [rows, {"is_prefs": True}]


def preference_lifecycle_info_list(pref):
    lifecycle = [
        [_("UID"), pref.get_uid()],
        [_("Bypass errors"), pref.get_bypass_errors()],
        [_("Apply once"), pref.get_apply_once()],
    ]
    if pref.get_category() != Alterator.GPOPreferenceType.SHORTCUTS:
        lifecycle.append([_("Changed"), pref.get_changed()])
    lifecycle.append([_("Filters"), _format_filters(pref)])
    return lifecycle


def keyvalue_info_list(kv, with_previous=True):
    if with_previous:
        return [
            kv.get_key(),
            kv.get_value(),
            kv.get_previous_value(),
            {"type": kv.get_value_type(), "is_list": kv.get_is_list()},
        ]
    return [
        kv.get_key(),
        kv.get_value(),
        {"type": kv.get_value_type(), "is_list": kv.get_is_list()},
    ]


def gpo_info_list(gpo, with_previous=True, with_lifecycle=False):
    kvs = [
        keyvalue_info_list(kv, with_previous)
        for kv in sorted(gpo.get_keys() or [], key=lambda kv: kv.get_key())
    ]

    prefs = []
    for pref in gpo.get_preferences() or []:
        info = preference_info_list(pref, with_previous, with_lifecycle)
        if info is not None:
            prefs.append(info)

    return [
        ["GPO", gpo.get_name()],
        [_("Path"), gpo.get_path()],
        [_("Version"), gpo.get_version()],
        ["GUID", gpo.get_guid()],
        [_("Keys"), kvs or None],
        [_("Preferences"), prefs or None],
    ]
