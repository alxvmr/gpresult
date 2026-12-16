import ast
import gettext
from textwrap import fill

from prettytable import PrettyTable

from . import gpr_info, gpr_system

gettext.bindtextdomain("gpresult", None)
gettext.textdomain("gpresult")
_ = gettext.gettext

COLUMN_WIDTH = None


def add_offset(table_str, offset):
    table_split = table_str.split("\n")

    for i in range(len(table_split)):
        table_split[i] = " " * offset + table_split[i]

    return "\n".join(table_split)


def get_lists_formatted_output(data, offset, is_rec=False):
    mytable = PrettyTable()
    mytable.border = False
    mytable.header = False
    mytable.right_padding_width = 3
    if is_rec:
        mytable.left_padding_width = 0

    for j, row in enumerate(data):
        is_last_obj = j == len(data) - 1

        for i in range(len(row)):
            if isinstance(row[i], dict):
                if row[i].get("is_list", None):
                    # list to join str output (for KeyValue)

                    # TODO: add to log
                    # This is a quick fix for a problem where
                    # in the list a string is framed with u0230
                    # instead of the normal quote character
                    # (see gpupdate PR #207)
                    try:
                        ast.literal_eval(row[1])
                    except SyntaxError:
                        row[1] = row[1].replace("″", "'")

                    values_list_cur = ast.literal_eval(row[1])
                    row[1] = "\n".join(values_list_cur)

                    if type(row[2]) is str and row[2] != "-":
                        # TODO: add to log
                        try:
                            ast.literal_eval(row[2])
                        except SyntaxError:
                            row[2] = row[2].replace("″", "'")

                        values_list_prev = ast.literal_eval(
                            row[2]
                        )  # what to be if send None??? - ok
                        row[2] = "\n".join(values_list_prev)

                del row[i]
                break

            if isinstance(row[i], list):
                row[i] = get_lists_formatted_output(row[i], 0, True)
                if not is_last_obj and is_rec:
                    row[i] += "\n"

            elif row[i] is True:
                row[i] = _("Yes")
            elif row[i] is False:
                row[i] = _("No")
            elif str(row[i]) == "None":
                row[i] = "-"

            elif isinstance(row[i], str) and COLUMN_WIDTH:
                row[i] = fill(str(row[i]), COLUMN_WIDTH)

        mytable.add_row(row)

    for field in mytable.field_names:
        mytable.align[field] = "l"

    return add_offset(mytable.get_string(), offset)


def get_raw_output(data):
    s = ""

    for i in range(len(data)):
        row = []
        for j in range(len(data[i])):
            data[i][j] = str(data[i][j])
            if data[i][j] == "None":
                data[i][j] = "-"
            row.append(data[i][j])
        s += " ".join(row) + "\n"

    return s[:-1]


def get_list_output(items, offset):
    s = ""
    for e in items:
        s += " " * offset + e + "\n"

    return s[:-1]


def header_gen():
    timest = gpr_system.get_timestamp()
    s = _("\nCreated on {}").format(timest)

    return {"body": s, "type": "str"}


def rsop_gen(type, username=None, remote_host=None):
    header = _("The resulting set of policies")

    sys_info = (
        [[_("Computer name"), remote_host]] if remote_host else gpr_system.os_conf()
    )

    if username is not None:
        sys_info.append([_("User name"), username])
    elif type == "user" and not remote_host:
        sys_info.append(gpr_system.get_user_home_dir())

    return {
        "header": header,
        "body": [{"body": sys_info, "type": "format"}],
        "type": "section",
    }


def policies_gen(gpos, type, is_cmd, previous, with_lifecycle=False):
    header = _("Applied Group Policy Objects")
    body = []

    if type == "raw" or (is_cmd and type == "common"):
        render_type = "raw" if type == "raw" else "format"

        if any(gpos):
            kvs = []

            for gpo in gpos:
                kvs.extend(gpo.get_keys() or [])

            kvs.sort(key=lambda kv: kv.get_key())

            if previous:
                if type != "raw":
                    for kv in kvs:
                        body.append(
                            [
                                kv.get_key(),
                                kv.get_value(),
                                kv.get_previous_value(),
                            ]
                        )
                else:
                    for kv in kvs:
                        body.append(
                            [
                                kv.get_key(),
                                kv.get_previous_value(),
                            ]
                        )
            else:
                for kv in kvs:
                    body.append(
                        [
                            kv.get_key(),
                            kv.get_value(),
                        ]
                    )

        return {
            "body": body,
            "type": render_type,
        }

    if type == "list" or type == "list_raw":
        render_type = "format" if type == "list" else "raw"
        policy_guid = []

        seen = set()
        for gpo in gpos:
            guid = gpo.get_guid()
            name = gpo.get_name()
            key = (guid, name)
            if key in seen:
                continue
            seen.add(key)
            policy_guid.append([name, guid])

        return {
            "body": policy_guid,
            "type": render_type,
        }

    if type == "verbose":
        for gpo in gpos:
            info = gpr_info.gpo_info_list(
                gpo, with_previous=previous, with_lifecycle=with_lifecycle
            )
            body.append({"body": info, "type": "format"})

    elif type == "common":
        names_gpos = []
        for gpo in gpos:
            names_gpos.append(gpo.get_name())

        body.append(
            {
                "body": names_gpos,
                "type": "list",
            }
        )

    return {"header": header, "body": body, "type": "subsection"}


def settings_gen(
    gpos,
    obj_type,
    output_type="common",
    is_cmd=False,
    previous=True,
    with_lifecycle=False,
):
    if (
        output_type == "raw"
        or output_type == "list"
        or output_type == "list_raw"
        or (is_cmd and output_type == "common")
    ):
        return policies_gen(gpos, output_type, is_cmd, previous, with_lifecycle)

    policies = policies_gen(gpos, output_type, is_cmd, previous, with_lifecycle)

    if obj_type == "user":
        header = _("USER SETTINGS")
    elif obj_type == "machine":
        header = _("MACHINE SETTINGS")

    return {"header": header, "body": [policies], "type": "section"}


def gen(
    user_gpos,
    machine_gpos,
    obj_type,
    output_type,
    is_cmd,
    previous,
    with_lifecycle=False,
    username=None,
    remote_host=None,
):
    data = []

    if (
        output_type == "raw"
        or output_type == "list"
        or output_type == "list_raw"
        or (is_cmd and output_type == "common")
    ):
        data.extend(
            [
                settings_gen(
                    user_gpos + machine_gpos,
                    obj_type,
                    output_type,
                    is_cmd,
                    previous,
                    with_lifecycle,
                )
            ]
        )

    elif output_type == "verbose" or output_type == "common":
        if not is_cmd:
            data.extend(
                [
                    header_gen(),
                    rsop_gen(obj_type, username, remote_host),
                ]
            )

        if obj_type:
            gpos = user_gpos if obj_type == "user" else machine_gpos
            set_gen = settings_gen(
                gpos, obj_type, output_type, is_cmd, previous, with_lifecycle
            )

            if (
                is_cmd
                and len(set_gen["body"]) == 1
                and not len(set_gen["body"][0]["body"])
            ):
                return data

            data.append(set_gen)

        else:
            for t, gpos in (("user", user_gpos), ("machine", machine_gpos)):
                set_gen = settings_gen(
                    gpos, t, output_type, is_cmd, previous, with_lifecycle
                )

                if (
                    is_cmd
                    and len(set_gen["body"]) == 1
                    and not len(set_gen["body"][0]["body"])
                ):
                    continue

                data.append(set_gen)

    return data


def show_helper(data, offset):
    for i, elem in enumerate(data):
        if elem["type"] == "section":
            print("\n" + offset * " " + elem["header"])
            print(offset * " " + len(elem["header"]) * "-")

            show_helper(elem["body"], offset + 4)

        if elem["type"] == "subsection":
            print(offset * " " + elem["header"])
            print(offset * " " + len(elem["header"]) * "-")

            show_helper(elem["body"], offset + 4)

        if elem["type"] == "format":
            # To have an indentation between formatted lists,
            # but no top and bottom indentation
            if i:
                print("")
            print(get_lists_formatted_output(elem["body"], offset)[:-1])

        if elem["type"] == "raw":
            print(get_raw_output(elem["body"]))

        if elem["type"] == "str":
            print(elem["body"])

        if elem["type"] == "list":
            print(get_list_output(elem["body"], offset))


def show(
    user_gpos,
    machine_gpos,
    obj_type,
    output_type="common",
    is_cmd=False,
    previous=True,
    width=None,
    with_lifecycle=False,
    username=None,
    remote_host=None,
):
    global COLUMN_WIDTH
    COLUMN_WIDTH = width

    data = gen(
        user_gpos,
        machine_gpos,
        obj_type,
        output_type,
        is_cmd,
        previous,
        with_lifecycle,
        username,
        remote_host,
    )
    offset = 0

    show_helper(data, offset)
