import argparse
import gettext
import sys
from contextlib import suppress
from uuid import uuid4

import gi

gi.require_version("Alterator", "1.0")

from gi.repository import Alterator, GLib  # noqa: E402

from . import gpr_get_policies, gpr_html, gpr_show, gpr_system  # noqa: E402

gettext.bindtextdomain("gpresult", None)
gettext.textdomain("gpresult")
_ = gettext.gettext


class CustomAction(argparse._StoreTrueAction):
    def __call__(self, parser, namespace, values=True, option_string=None):
        self.values = values

        if "ordered_args" not in namespace:
            setattr(namespace, "ordered_args", [])

        previous = namespace.ordered_args
        previous.append(self.dest)
        setattr(namespace, "ordered_args", previous)


def get_selected_option(parser, is_cmd):
    last_opt = None

    try:
        selected_opts = parser.ordered_args
    except AttributeError:
        return last_opt

    if len(selected_opts):
        if not is_cmd and len(set(selected_opts) & {"list", "raw"}) == 2:
            last_opt = "list_raw"
        else:
            last_opt = selected_opts[-1]

    return last_opt


def validate_width(w):
    if w and w <= 0:
        return None
    return w


def validate_html_filename(value: str) -> str:
    if not value.strip():
        raise argparse.ArgumentTypeError(_("HTML report filename must not be empty"))
    return value


def validate_username(value: str) -> str:
    if not value.strip():
        raise argparse.ArgumentTypeError(_("User name must not be empty"))
    return value


def parse_remote(value: str):
    user, _sep, host = value.rpartition("@")
    if (
        not user
        or not host
        or user.startswith("-")
        or host.startswith("-")
        or "/" in value
        or not value.isprintable()
        or any(c.isspace() for c in value)
    ):
        raise argparse.ArgumentTypeError(_("Expected USER@HOST"))
    return user, host


def parse_cli_arguments():
    argparser = argparse.ArgumentParser(
        description=_("Information about applied policies"),
        formatter_class=argparse.RawTextHelpFormatter,
    )

    argparser.add_argument(
        "--remote",
        metavar="USER@HOST",
        type=parse_remote,
        help=_("Connect to a remote computer over SSH"),
    )

    argparser.add_argument(
        "-r",
        "--raw",
        action=CustomAction,
        help=_("Output format: display of policy keys, values and previous values"),
    )

    argparser.add_argument(
        "-c",
        "--common",
        action=CustomAction,
        help=_(
            "Output format: common output including environment information; outputs only the names of applied policies"
        ),
    )

    argparser.add_argument(
        "-v",
        "--verbose",
        action=CustomAction,
        help=_(
            "Output format (DEFAULT): is similar to the common output, in addition, the applied keys, policy values  and preferences are also output"
        ),
    )

    argparser.add_argument(
        "-l",
        "--list",
        action=CustomAction,
        help=_(
            "Output format: output of GPO names and their GUIDs\n"
            "* Not applicable with <-i>/<--policy_guid> and <-n>/<--policy_name>"
        ),
    )

    argparser.add_argument(
        "-p",
        "--previous",
        action="store_true",
        help=_("Show previous values for policy keys and preferences"),
    )

    argparser.add_argument(
        "-w",
        "--width",
        help=_(
            "Set column widths for outputting internal tables (keys and values, preferences, ...)\n"
            "* If the specified value is less than or equal to 0, the width of the columns\n"
            "  will be equal to the maximum length of the row\n"
            "* By default, the column width is equal to the length of the maximum row\n"
            "* If the length of the maximum string is less than the specified value, the width will not change"
        ),
        default=None,
        type=int,
    )

    argparser.add_argument(
        "-i",
        "--policy_guid",
        help=_(
            "Information about policy keys and values by guid\n"
            "* Not applicable with <-l>/<--list>"
        ),
        type=str,
    )

    argparser.add_argument(
        "-n",
        "--policy_name",
        help=_(
            "Information about policy keys and values by name\n"
            "* Not applicable with <-l>/<--list>"
        ),
        type=str,
    )

    argparser.add_argument(
        "-u",
        "--user",
        action="store_true",
        help=_("Show only user policies"),
    )

    group = argparser.add_mutually_exclusive_group()
    group.add_argument(
        "-m",
        "--machine",
        action="store_true",
        help=_("Show only machine policies"),
    )

    group.add_argument(
        "--username",
        metavar="NAME",
        type=validate_username,
        help=_("Select the user for the report (default: current user or SSH login)"),
    )

    argparser.add_argument(
        "-H",
        "--html",
        metavar="FILE",
        type=validate_html_filename,
        help=_("Save HTML report to file (append .html if omitted)"),
    )

    return argparser.parse_args()


def main():
    args = parse_cli_arguments()

    output_format = get_selected_option(args, any([args.policy_name, args.policy_guid]))

    if not output_format:
        output_format = "verbose"

    obj = None
    is_cmd = False
    cmd = None
    cmd_arg = None

    if args.user:
        obj = "user"

    elif args.machine:
        obj = "machine"

    username = None
    remote_host = None
    if args.remote:
        login, remote_host = args.remote
        if obj != "machine":
            username = args.username or login
    elif obj != "machine" or args.html is not None:
        try:
            username = gpr_system.get_user_name(args.username)
        except KeyError:
            if args.username is not None:
                print(_("User {!r} not found").format(args.username), file=sys.stderr)
            else:
                print(_("Failed to determine the current user"), file=sys.stderr)
            return 1

    if args.policy_guid or args.policy_name:
        if output_format in ["raw", "common", "verbose"]:
            is_cmd = True

            if args.policy_guid:
                if args.policy_guid[0] != "{" and args.policy_guid[-1] != "}":
                    args.policy_guid = "{" + args.policy_guid + "}"

                cmd = "guid"
                cmd_arg = args.policy_guid.upper()

            elif args.policy_name:
                cmd = "name"
                cmd_arg = args.policy_name

        else:
            return 0

    lib = Alterator.Glib.new()
    if args.remote:
        connection = Alterator.DBusConnection.new_remote(
            f"gpresult_{uuid4().hex}", login, remote_host
        )
        if connection is None:
            print(_("Failed to create remote connection"), file=sys.stderr)
            return 1
    else:
        connection = Alterator.DBusConnection.new_local()
    try:
        init_with_flags = getattr(lib, "init_sync_with_flags", None)
        if init_with_flags is None:
            initialized = lib.init_sync(connection)
        else:
            initialized = init_with_flags(connection, Alterator.GlibInitFlags.GPRESULT)

        if not initialized:
            print(_("Failed to initialize libalterator-glib"), file=sys.stderr)
            return 1

        manager = lib.get_gpresult_manager()
        if manager is None:
            print(_("Failed to get GPResult manager"), file=sys.stderr)
            return 1

        user_gpos, machine_gpos = gpr_get_policies.get_policies(
            manager, obj, cmd=cmd, cmd_arg=cmd_arg, username=username
        )
    except GLib.Error as error:
        print(f"gpresult: {error.message}", file=sys.stderr)
        return 1
    finally:
        if args.remote:
            lib.disconnect()

    if user_gpos is None:
        if args.remote and args.username:
            message = _("No applied policy data for user {!r}").format(username)
            print(f"gpresult: {message}", file=sys.stderr)
            if obj == "user":
                return 1
        user_gpos = []

    if args.html is not None:
        try:
            report_path = gpr_html.save(
                user_gpos,
                machine_gpos,
                obj,
                filepath=args.html,
                previous=args.previous,
                username=username,
                remote_host=remote_host,
            )
        except (OSError, ValueError) as error:
            print(
                "gpresult: " + _("Failed to save HTML report: {}").format(error),
                file=sys.stderr,
            )
            return 1

        try:
            print(_("HTML report saved to {}").format(report_path), flush=True)
        except (OSError, ValueError) as error:
            # Prevent another flush of the failed stream at interpreter shutdown.
            with suppress(OSError, ValueError):
                sys.stdout.close()
            print(
                "gpresult: "
                + _("Failed to write to standard output: {}").format(error),
                file=sys.stderr,
            )
            return 1
    else:
        gpr_show.show(
            user_gpos,
            machine_gpos,
            obj,
            output_format,
            is_cmd,
            previous=args.previous,
            width=validate_width(args.width),
            with_lifecycle=output_format in ("verbose", "raw"),
            username=username if args.username or args.remote else None,
            remote_host=remote_host,
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
