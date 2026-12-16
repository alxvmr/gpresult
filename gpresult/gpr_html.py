import errno
import gettext
import html
import os
import socket
from pathlib import Path
from typing import Union

import gi

gi.require_version("Alterator", "1.0")

from gi.repository import Alterator  # noqa: E402

from . import gpr_info, gpr_system  # noqa: E402

gettext.bindtextdomain("gpresult", None)
gettext.textdomain("gpresult")
_ = gettext.gettext

_ASSET_DIR = Path(__file__).resolve().parent / "assets"


def _read_asset(name):
    return (_ASSET_DIR / name).read_text(encoding="utf-8")


CSS = _read_asset("gpr_html.css")
JS = _read_asset("gpr_html.js")

PREF_GROUP_TITLES = {
    Alterator.GPOPreferenceType.FILES: "Files",
    Alterator.GPOPreferenceType.FOLDERS: "Folders",
    Alterator.GPOPreferenceType.INIFILES: "Ini Files",
    Alterator.GPOPreferenceType.DRIVES: "Drive Maps",
    Alterator.GPOPreferenceType.ENVIRONMENTVARIABLES: "Environment",
    Alterator.GPOPreferenceType.NETWORKSHARES: "Network Shares",
    Alterator.GPOPreferenceType.SHORTCUTS: "Shortcuts",
}

PREF_GROUP_ORDER = [
    Alterator.GPOPreferenceType.FILES,
    Alterator.GPOPreferenceType.FOLDERS,
    Alterator.GPOPreferenceType.INIFILES,
    Alterator.GPOPreferenceType.DRIVES,
    Alterator.GPOPreferenceType.ENVIRONMENTVARIABLES,
    Alterator.GPOPreferenceType.NETWORKSHARES,
    Alterator.GPOPreferenceType.SHORTCUTS,
]

if hasattr(Alterator.GPOPreferenceType, "SCRIPTS"):
    PREF_GROUP_TITLES[Alterator.GPOPreferenceType.SCRIPTS] = "Scripts"
    PREF_GROUP_ORDER.append(Alterator.GPOPreferenceType.SCRIPTS)


def esc(value):
    if value is None:
        return ""
    return html.escape(str(value))


def esc_js(value):
    return str(value).replace("\\", "\\\\").replace('"', '\\"')


def js_strings():
    return (
        'var strShow = "{}";\n'
        'var strHide = "{}";\n'
        'var strShowAll = "{}";\n'
        'var strHideAll = "{}";\n'
        "var strShowHide = 1;\n"
    ).format(
        esc_js(_("show")),
        esc_js(_("hide")),
        esc_js(_("show all")),
        esc_js(_("hide all")),
    )


def fmt(value):
    if value is True:
        return _("Yes")
    if value is False:
        return _("No")
    if value is None or str(value) == "None":
        return "-"
    return str(value)


def section(level, title, inner, expanded=False, h_variant=False):
    cls = f"he{level}"
    if h_variant:
        cls += "h"
    if expanded:
        cls += "_expanded"

    return (
        f'<div class="{cls}"><span class="sectionTitle" tabindex="0">{esc(title)}</span>'
        '<a class="expando" href="#"></a></div>\n'
        f'<div class="container">{inner}</div>\n'
    )


def info_table(rows, previous=False):
    css_class = "info3" if previous else "info"
    out = [f'<table class="{css_class}">']
    if previous:
        headers = (_("Setting"), _("State"), _("Previous Value"))
        columns = "".join(f'<th scope="col">{esc(title)}</th>' for title in headers)
        out.append(f"<tr>{columns}</tr>")
    for label, *values in rows:
        texts = [fmt(value) for value in values]
        if all(text == "-" for text in texts):
            continue
        cells = "".join(f"<td>{esc(text)}</td>" for text in texts)
        out.append(f"<tr><td><strong>{esc(label)}</strong></td>{cells}</tr>")
    out.append("</table>")
    return "".join(out)


def extract_domain(gpos):
    for gpo in gpos:
        path = gpo.get_path() or ""
        marker = "gpo_cache/"
        idx = path.find(marker)
        if idx != -1:
            tail = path[idx + len(marker) :]
            return tail.split("/")[0].lower()
    return None


def netbios_domain(gpos):
    domain = extract_domain(gpos)
    return domain.split(".")[0].upper() if domain else None


def qualify(netbios, name):
    return f"{netbios}\\{name}" if netbios else name


def general_section(obj_type, gpos, username=None, remote_host=None):
    rows = []
    domain = extract_domain(gpos)
    netbios = netbios_domain(gpos)

    if obj_type == "machine":
        host = remote_host or qualify(netbios, socket.gethostname().split(".")[0])
        rows.append([_("Computer name"), host])
    else:
        user = qualify(netbios, username) if username else None
        rows.append([_("User name"), user])

    rows.append([_("Domain"), domain])

    body = f'<div class="he2i">{info_table(rows)}</div>'
    return section(0, _("General"), body, expanded=True, h_variant=True)


def keys_values_table(kvs, previous=False):
    css_class = "info4" if previous else "info3"
    out = [f'<table class="{css_class}">']

    if previous:
        out.append(
            '<tr><th scope="col">{}</th><th scope="col">{}</th>'
            '<th scope="col">{}</th><th scope="col">{}</th></tr>'.format(
                esc(_("Setting")),
                esc(_("State")),
                esc(_("Previous Value")),
                esc(_("Winning GPO")),
            )
        )
    else:
        out.append(
            '<tr><th scope="col">{}</th><th scope="col">{}</th>'
            '<th scope="col">{}</th></tr>'.format(
                esc(_("Setting")), esc(_("State")), esc(_("Winning GPO"))
            )
        )

    for kv, gpo_name in sorted(kvs, key=lambda pair: pair[0].get_key()):
        if previous:
            out.append(
                "<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>".format(
                    esc(kv.get_key()),
                    esc(fmt(kv.get_value())),
                    esc(fmt(kv.get_previous_value())),
                    esc(gpo_name or "-"),
                )
            )
        else:
            out.append(
                "<tr><td>{}</td><td>{}</td><td>{}</td></tr>".format(
                    esc(kv.get_key()), esc(fmt(kv.get_value())), esc(gpo_name or "-")
                )
            )
    out.append("</table>")
    return "".join(out)


def pref_titles(pref):
    category = pref.get_category()
    if category == Alterator.GPOPreferenceType.FILES:
        target = (
            pref.props.target_path or pref.props.source or pref.props.from_path or ""
        )
        return (
            _("File") + " (" + _("Target Path") + ": " + str(target) + ")",
            Path(str(target)).name or str(target),
        )
    if category == Alterator.GPOPreferenceType.FOLDERS:
        path = pref.props.path or ""
        return (
            _("Folder") + " (" + _("Path") + ": " + str(path) + ")",
            Path(str(path)).name or str(path),
        )
    if category == Alterator.GPOPreferenceType.INIFILES:
        return (
            _("Ini File")
            + " ("
            + _("File Path")
            + ": "
            + str(pref.props.path or "")
            + ", "
            + _("Section Name")
            + ": "
            + str(pref.props.section or "")
            + ", "
            + _("Property Name")
            + ": "
            + str(pref.props.property or "")
            + ")",
            str(pref.props.property or pref.props.path or ""),
        )
    if category == Alterator.GPOPreferenceType.DRIVES:
        path = pref.props.path or ""
        return (_("Drive Map") + " (" + str(path) + ")", str(pref.props.label or path))
    if category == Alterator.GPOPreferenceType.ENVIRONMENTVARIABLES:
        return (
            _("Environment") + " (" + str(pref.props.name or "") + ")",
            str(pref.props.name or ""),
        )
    if category == Alterator.GPOPreferenceType.NETWORKSHARES:
        return (
            _("Network Share") + " (" + str(pref.props.name or "") + ")",
            str(pref.props.name or ""),
        )
    if category == Alterator.GPOPreferenceType.SHORTCUTS:
        return (
            _("Shortcut") + " (" + str(pref.props.name or "") + ")",
            str(pref.props.name or ""),
        )
    if category == Alterator.GPOPreferenceType.SCRIPTS:
        path = pref.props.path or ""
        return (
            _("Script") + " (" + path + ")",
            Path(path).name or path,
        )

    return (str(category), str(category))


def preference_item(pref, previous=False):
    item_title, instance = pref_titles(pref)
    previous = previous and hasattr(pref, "get_previous")

    rows, _meta = gpr_info.preference_info_list(
        pref, with_previous=previous, with_lifecycle=True
    )

    winning = '<div class="he4i">{}</div>'.format(
        info_table([[_("Winning GPO"), pref.get_policy_name()]])
    )
    general = section(
        4,
        _("General"),
        f'<div class="he4i">{info_table(rows, previous)}</div>',
        h_variant=True,
    )

    intro = (
        '<div class="he4i">'
        + esc(
            _(
                "The following settings have applied to this object. Within "
                "this category, settings nearest the top of the report are "
                "the prevailing settings when resolving conflicts."
            )
        )
        + "</div>"
    )
    instance_inner = winning + general
    instance_section = section(4, instance, instance_inner)

    return section(3, item_title, intro + instance_section)


def preferences_section(gpos, previous=False):
    grouped = {}
    for gpo in gpos:
        for pref in gpo.get_preferences() or []:
            grouped.setdefault(pref.get_category(), []).append(pref)

    if not grouped:
        return None

    groups_html = []
    for ptype in PREF_GROUP_ORDER:
        prefs = grouped.get(ptype)
        if not prefs:
            continue
        items = "".join(preference_item(p, previous) for p in prefs)
        title = _(PREF_GROUP_TITLES.get(ptype, ptype))
        groups_html.append(section(2, title, items))

    if not groups_html:
        return None

    return section(
        1, _("Preferences"), "".join(groups_html), expanded=True, h_variant=True
    )


def settings_section(obj_type, gpos, previous=False):
    kvs = []
    for gpo in gpos:
        gpo_name = gpo.get_name()
        for kv in gpo.get_keys() or []:
            kvs.append((kv, gpo_name))

    blocks = []

    if kvs:
        admin = section(
            1,
            _("Administrative Templates"),
            f'<div class="he4i">{keys_values_table(kvs, previous)}</div>',
        )
        blocks.append(section(1, _("Policies"), admin, expanded=True, h_variant=True))

    prefs = preferences_section(gpos, previous)
    if prefs:
        blocks.append(prefs)

    if not blocks:
        return None

    return section(0, _("Settings"), "".join(blocks), expanded=True, h_variant=True)


def gpo_objects_section(gpos):
    seen = set()
    items = []

    for gpo in gpos:
        name = gpo.get_name()
        guid = gpo.get_guid()
        marker = (name, guid)
        if marker in seen:
            continue
        seen.add(marker)

        title = "{} [{}]".format(name, guid or "Local")
        rows = [
            [_("Link Location"), gpo.get_path()],
            [_("Revision"), gpo.get_version()],
            ["GUID", guid],
        ]
        body = f'<div class="he4i">{info_table(rows)}</div>'
        items.append(section(2, title, body))

    if not items:
        return None

    applied = section(
        1, _("Applied GPOs"), "".join(items), expanded=True, h_variant=True
    )
    return section(0, _("Group Policy Objects"), applied, expanded=True, h_variant=True)


def details_section(obj_type, gpos, previous=False, username=None, remote_host=None):
    if not gpos:
        return None

    title = _("Computer Details") if obj_type == "machine" else _("User Details")

    inner = [general_section(obj_type, gpos, username, remote_host)]

    settings = settings_section(obj_type, gpos, previous)
    if settings:
        inner.append(settings)

    objects = gpo_objects_section(gpos)
    if objects:
        inner.append(objects)

    return section(0, title, "".join(inner), expanded=True)


def build_report(
    user_gpos, machine_gpos, obj_type, previous=False, username=None, remote_host=None
):
    netbios = netbios_domain(user_gpos + machine_gpos)
    user = qualify(netbios, username) if username else "-"
    host = remote_host or qualify(netbios, socket.gethostname().split(".")[0])
    name_label = (
        host
        if remote_host and obj_type == "machine"
        else _("{user} on {computer}").format(user=user, computer=host)
    )
    timestamp = gpr_system.get_timestamp()

    parts = [
        '<html dir="ltr">\n<head>\n',
        '<meta http-equiv="Content-Type" content="text/html; charset=UTF-8" />\n',
        f"<title>{esc(name_label)}</title>\n",
        f'<style type="text/css">{CSS}</style>\n',
        f'<script type="text/javascript">{js_strings()}{JS}</script>\n',
        "</head>\n",
        '<body onload="window_onload();" onclick="return document_onclick(event);" '
        'onkeypress="return document_onkeypress(event);">\n',
        '<table class="title">\n',
        '<tr><td colspan="2" class="rsopheader">{}</td></tr>\n'.format(
            esc(_("Group Policy Results"))
        ),
        f'<tr><td colspan="2" class="rsopname">{esc(name_label)}</td></tr>\n',
        '<tr><td id="dtstamp">{} {}</td>'
        '<td><div id="objshowhide" tabindex="0" '
        'onclick="objshowhide_onClick();return false;"></div></td></tr>\n'.format(
            esc(_("Data collected on:")), esc(timestamp)
        ),
        "</table>\n",
        '<div class="rsopsettings">\n',
    ]

    for obj_type_iter, gpos in (("machine", machine_gpos), ("user", user_gpos)):
        if obj_type and obj_type != obj_type_iter:
            continue
        block = details_section(obj_type_iter, gpos, previous, username, remote_host)
        if block:
            parts.append(block)

    parts.append("</div>\n</body>\n</html>\n")
    return "".join(parts)


def normalize_report_path(filepath: Union[str, Path]) -> Path:
    filename = str(filepath)
    if not filename.strip():
        raise ValueError(_("HTML report filename must not be empty"))

    path = Path(filename)
    if filename.endswith("/") or path.is_dir():
        raise IsADirectoryError(errno.EISDIR, os.strerror(errno.EISDIR), filename)

    if not path.name.lower().endswith(".html"):
        path = path.with_name(path.name + ".html")
    return path


def save(
    user_gpos,
    machine_gpos,
    obj_type,
    filepath="gpresult.html",
    previous=False,
    username=None,
    remote_host=None,
) -> Path:
    path = normalize_report_path(filepath)
    report = build_report(
        user_gpos, machine_gpos, obj_type, previous, username, remote_host
    )

    with path.open("w", encoding="utf-8") as f:
        f.write(report)

    return path
