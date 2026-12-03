# Copyright (c) 2025-2026 Sunet.
# Contributor: Kristofer Hallin
#
# This file is part of Sunet Scribe.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import secrets

from fastapi import Request
from nicegui import app, ui
from pages.admin import create as create_admin
from pages.cookies import create as create_cookies
from pages.home import create as create_files_table
from pages.record import create as create_record
from pages.srt import create as create_srt
from pages.status import create as create_status
from pages.user import create as create_user_page
from pages.view import create as create_view
from utils.styles import default_styles
from utils.common import render_cookie_notice_row
from utils.settings import get_settings
from utils.token import (
    exchange_login_code,
    get_user_data,
    get_user_status,
    get_token_is_valid,
)
from utils.passphrase_strength import (
    MIN_LENGTH,
    head_html as passphrase_head,
    hints,
    is_weak,
    meter,
    reader_words,
    refusal,
    unlock_verdict,
    verdict,
)
from utils.helpers import (
    encryption_password_set,
    encryption_password_verify,
    reset_password,
    storage_encrypt,
)

settings = get_settings()

create_files_table()
create_srt()
create_admin()
create_user_page()
create_status()
create_view()
create_record()
create_cookies()


@ui.page("/")
async def index(request: Request) -> None:
    """
    Index page with login.
    """

    # This page does not go through page_init, so it sets its own title.
    # WCAG 2.4.2.
    ui.page_title(f"{settings.TAB_TITLE} - Sign in")

    ui.add_head_html(default_styles)
    # The passphrase meter's script and styles. In the head, before the
    # client connects, so they are in the page itself: a script added later,
    # over the socket, is never run.
    ui.add_head_html(passphrase_head())

    # No min-height/padding here on purpose: once the notice is
    # acknowledged, render_cookie_notice_row renders nothing and this
    # header should collapse to zero height rather than leave an empty
    # bar above the sign-in card. See issue #140.
    #
    # This still carries its own left/right padding, though: NiceGUI's
    # own .nicegui-header class (nicegui.css) gives every ui.header(),
    # including this one, "padding: 1rem" by default -- there is
    # nothing here to override it, unlike page_init's headers, which
    # set their own padding inline. --cookie-notice-inset-x tells
    # render_cookie_notice_row() what that real padding is, so its
    # background still bleeds flush with this header's actual edges
    # rather than the 0px it would otherwise assume for a header with
    # no inline padding of its own. 1rem is NiceGUI's default at the
    # page's default root font size (16px); hardcoded here, not
    # computed, since this value is cancelling a specific class's
    # specific default, not expressing a design choice of its own.
    #
    # Otherwise the header is dressed like page_init's, so the notice looks
    # the same signed in and out. No vertical padding, so the row sits flush
    # with the top and the header collapses once the notice is gone.
    with ui.header().style(
        "justify-content: space-between;"
        " background-color: var(--color-header-bg);"
        " padding: 0 16px;"
        " --cookie-notice-inset-x: 16px;"
    ):
        render_cookie_notice_row()

    # The backend's OIDC callback redirects here with a one-time code, not
    # with the tokens themselves. Anything in a query string ends up in the
    # browser's history, in the referrer of whatever this page loads next
    # and in every access log on the way -- fine for a code that this
    # request is about to spend, not for an id token and a refresh token.
    code = request.query_params.get("code")
    login_error = request.query_params.get("error")

    if "_scribe_bk" not in app.storage.browser:
        app.storage.browser["_scribe_bk"] = secrets.token_hex(32)

    # Wait for client connection before accessing user storage.
    await ui.context.client.connected()

    if code:
        tokens = await exchange_login_code(code)

        if tokens:
            app.storage.user["token"] = tokens["token"]
            app.storage.user["refresh_token"] = tokens.get("refresh_token")
        else:
            login_error = "login_failed"

        # Take the spent code out of the address bar, so a reload does not
        # try it again and it does not sit in the history.
        ui.run_javascript("history.replaceState({}, '', '/')")

    if login_error:
        ui.notify("Login failed, please try again.", color="negative")

    client = ui.context.client

    # Set the users timezone
    timezone = "UTC"
    if client.has_socket_connection:
        try:
            timezone = await ui.run_javascript(
                "Intl.DateTimeFormat().resolvedOptions().timeZone", timeout=5.0
            )
        except (TimeoutError, Exception):
            pass

    # Client may have disconnected during the awaits above; user storage is
    # torn down on disconnect, so skip remaining work to avoid an
    # AssertionError on session lookup.
    if not client.has_socket_connection:
        return

    app.storage.user["timezone"] = timezone

    # Always use auto mode on the landing page (user hasn't logged in yet)
    ui.dark_mode(None)

    prefers_dark = False
    try:
        prefers_dark = await ui.run_javascript(
            "window.matchMedia('(prefers-color-scheme: dark)').matches",
            timeout=5.0,
        )
    except (TimeoutError, Exception):
        pass

    if not client.has_socket_connection:
        return

    app.storage.user["_resolved_dark"] = bool(prefers_dark)

    if (
        app.storage.user.get("token")
        and app.storage.user.get("refresh_token")
        and get_user_status()
    ):
        user_data = get_user_data()

        # Sync dark mode preference from backend
        # Backend stores "dark", "light", or "auto"
        match user_data.get("dark_mode", "auto"):
            case "dark":
                app.storage.user["dark_mode"] = True
            case "light":
                app.storage.user["dark_mode"] = False
            case _:
                app.storage.user["dark_mode"] = None

        ui.dark_mode(app.storage.user["dark_mode"])

        # If the user has encryption settings but no password in storage,
        # prompt for password. If the user has no encryption settings, prompt
        # to set a password.
        if not user_data["encryption_settings"]:
            with ui.dialog().props(
                'aria-label="Set your encryption passphrase"'
            ) as dialog:
                with ui.card():
                    ui.label("Set your encryption passphrase").classes("text-h6").props(
                        "role=heading aria-level=2"
                    )
                    ui.label(
                        "This passphrase will be used to encrypt your files. It cannot be recovered if lost."
                    ).classes("text-subtitle2").style("margin-bottom: 10px;")
                    ui.label(
                        f"The passphrase must be at least {MIN_LENGTH} characters long."
                    ).classes("text-subtitle2").style("margin-bottom: 10px;")
                    hints()
                    # input-class marks the field for the strength meter
                    # (utils/passphrase_strength.py); the judgement is made
                    # in the browser, so nothing here listens to the value.
                    password_input = (
                        ui.input("Encryption Passphrase", password=True)
                        .props("autocomplete=new-password input-class=passphrase-field")
                        .style("width: 100%;")
                    )
                    meter(reader_words(user_data))
                    confirm_password_input = (
                        ui.input("Confirm Encryption Passphrase", password=True)
                        .props("autocomplete=new-password")
                        .style("width: 100%; margin-bottom: 10px;")
                    )
                    # An alert, so a screen reader hears why nothing happened
                    # when Set is pressed (3.3.1).
                    mismatch = f"Passphrases do not match or are less than {MIN_LENGTH} characters."
                    error_label = (
                        ui.label(mismatch)
                        .classes("passphrase-error")
                        .style("margin-bottom: 10px;")
                        .props("role=alert")
                    )
                    error_label.visible = False

                    async def set_encryption_password() -> None:
                        if (
                            password_input.value == confirm_password_input.value
                        ) and len(password_input.value) >= MIN_LENGTH:
                            refused = refusal(await verdict())

                            if refused:
                                error_label.set_text(refused)
                                error_label.visible = True
                                password_input.run_method("focus")
                                return

                            try:
                                encryption_password_set(password_input.value)
                            except Exception:
                                ui.notify(
                                    "Failed to set encryption passphrase.",
                                    color="negative",
                                    timeout=None,
                                    close_button="Close",
                                )
                                return

                            ui.notify(
                                "Encryption passphrase set successfully.",
                                color="positive",
                            )
                            dialog.close()
                            ui.navigate.to("/")

                        else:
                            error_label.set_text(mismatch)
                            error_label.visible = True

                    ui.button(
                        "Set Passphrase",
                        on_click=set_encryption_password,
                    ).props("color=black").style("margin-top: 10px;")
                dialog.open()
        else:
            with ui.dialog().props(
                'aria-label="Enter your encryption passphrase"'
            ) as dialog:
                with ui.card():
                    ui.label("Enter your encryption passphrase").classes(
                        "text-h6"
                    ).props("role=heading aria-level=2")
                    password_input = ui.input(
                        "Encryption Passphrase", password=True
                    ).style("width: 100%; margin-bottom: 10px;")
                    password_input.on(
                        "keydown.enter", lambda e: verify_encryption_password()
                    )
                    password_input.props(
                        "autofocus autocomplete=current-password "
                        "input-class=unlock-passphrase"
                    )

                    def weak_passphrase_dialog() -> None:
                        # Strongly advised, not forced: the passphrase is right,
                        # and resetting removes every file encrypted with it.
                        with ui.dialog().props(
                            'persistent aria-label="Your passphrase is weak"'
                        ) as weak_dialog:
                            with ui.card().style(
                                "width: 520px; max-width: 92vw; padding: 24px;"
                            ):
                                with ui.row().classes("items-center no-wrap").style(
                                    "gap: 12px; margin-bottom: 12px;"
                                ):
                                    ui.icon("warning", size="32px").props(
                                        'color=orange aria-hidden="true"'
                                    )
                                    ui.label("Your passphrase is weak").classes(
                                        "text-h6"
                                    ).props("role=heading aria-level=2")
                                ui.label(
                                    "Your passphrase is easy to guess. If a copy of your "
                                    "stored encryption key ever leaked, it could be "
                                    "cracked and your files read. We strongly recommend "
                                    "that you reset your encryption keys and choose a "
                                    "stronger passphrase."
                                ).classes("text-body2").style("margin-bottom: 16px;")
                                # What resetting costs, set apart: the one thing
                                # to read before pressing the red button.
                                with ui.column().style(
                                    "gap: 4px; margin-bottom: 20px; padding-left: 12px;"
                                    " border-left: 4px solid var(--color-text-danger);"
                                ):
                                    ui.label("Resetting cannot be undone").classes(
                                        "text-subtitle2"
                                    ).style("font-weight: 600;")
                                    ui.label(
                                        "Resetting permanently deletes all your previously "
                                        "encrypted files and cannot be undone. If you have "
                                        "files you need, download them first and then reset."
                                    ).classes("text-body2")
                                with ui.row().classes(
                                    "justify-between items-center w-full no-wrap"
                                ).style("gap: 8px;"):
                                    # Flat, so the dark theme styles it, with a
                                    # border in the text's own colour to keep it
                                    # visible beside the filled red button.
                                    ui.button(
                                        "Keep passphrase",
                                        on_click=lambda: ui.navigate.to("/home"),
                                    ).props("flat color=black").style(
                                        "border: 1px solid currentColor;"
                                    )
                                    ui.button(
                                        "Reset passphrase",
                                        on_click=lambda: reset_password(),
                                    ).props("color=red")

                        weak_dialog.open()

                    async def verify_encryption_password() -> None:
                        if password_input.value:
                            app.storage.user["encryption_password"] = storage_encrypt(
                                password_input.value,
                            )

                            if encryption_password_verify(password_input.value):
                                if is_weak(
                                    await unlock_verdict(reader_words(user_data))
                                ):
                                    weak_passphrase_dialog()
                                else:
                                    ui.navigate.to("/home")
                            else:
                                ui.notify(
                                    "Incorrect encryption passphrase.",
                                    color="negative",
                                    timeout=None,
                                    close_button="Close",
                                )

                        else:
                            ui.notify(
                                "Please enter your encryption passphrase.",
                                color="negative",
                                timeout=None,
                                close_button="Close",
                            )

                    def help_password() -> None:
                        with ui.dialog().props(
                            'aria-label="Help with Encryption Passphrase"'
                        ) as help_dialog:
                            with ui.card():
                                ui.label("Help with Encryption Passphrase").classes(
                                    "text-h6"
                                ).props("role=heading aria-level=2")
                                ui.label(
                                    "Without the correct passphrase, you will not be able to access your encrypted files. You can reset your passphrase but all your previously encrypted files will be permanently deleted."
                                ).classes("text-subtitle2").style(
                                    "margin-bottom: 10px;"
                                )
                                with ui.row().classes("justify-between w-full"):
                                    ui.button(
                                        "Close", on_click=lambda: ui.navigate.to("/")
                                    ).props("color=black").style("margin-top: 10px;")
                                    ui.button(
                                        "Reset Passphrase",
                                        on_click=lambda: reset_password(),
                                    ).props("color=red").style("margin-top: 10px;")

                            help_dialog.open()

                    with ui.row().classes("justify-between w-full"):
                        ui.button(
                            "Unlock",
                            on_click=verify_encryption_password,
                        ).props(
                            "color=black"
                        ).style("margin-top: 10px;")
                        ui.button("Help", on_click=help_password).props(
                            "color=red"
                        ).style("margin-top: 10px;")
                dialog.open()

    else:
        has_token = bool(
            app.storage.user.get("token") and app.storage.user.get("refresh_token")
        )

        if has_token and not get_token_is_valid():
            return ui.navigate.to("/logout")

        is_not_activated = has_token and not get_user_status()

        with ui.column().classes("w-full h-screen items-center justify-center"):
            with ui.card().style(
                "width: 500px; max-width: 90%; padding: 40px; border: 0; box-shadow: none;"
            ):
                with ui.column().classes("w-full items-center gap-4"):
                    # Decorative: the welcome text right below already
                    # names the service (settings.LANDING_TEXT, "Welcome to
                    # Sunet Scribe" by default), so the logo adds nothing a
                    # screen reader user would otherwise miss. NiceGUI's
                    # ui.image only takes a source, not alt text -- it has
                    # to be set through .props() instead (WCAG 1.1.1).
                    # aria-hidden is needed alongside alt="": NiceGUI wraps
                    # the real <img> in its own div carrying role="img",
                    # and an empty alt on the inner element does not by
                    # itself say the outer one is decorative too -- axe
                    # still flagged the wrapper as an unnamed image.
                    # aria-hidden removes the wrapper from the accessible
                    # tree outright, which is what "decorative" actually
                    # means here. Measured with axe's role-img-alt rule.
                    ui.image(f"static/{settings.LOGO_LANDING}").props(
                        'alt="" aria-hidden="true"'
                    ).style(
                        f"max-width: {settings.LOGO_LANDING_WIDTH}px; height: auto;"
                    )

                    ui.label(settings.LANDING_TEXT).classes(
                        "text-h5 text-center"
                    ).props("role=heading aria-level=1").style("margin-top: 20px;")

                    if is_not_activated:
                        with ui.card().classes("w-full no-shadow").style(
                            "background-color: var(--color-warning-bg); border: 1px solid var(--color-warning-border); padding: 20px; margin-top: 20px; min-height: 160px;"
                        ):
                            with ui.column().classes("items-center gap-3"):
                                ui.icon("warning", size="lg").style(
                                    "color: var(--color-warning-icon);"
                                )
                                ui.label("Account pending activation").classes(
                                    "text-h6"
                                ).props("role=heading aria-level=2")
                                ui.label(
                                    "Your account has been created but is not yet activated. Please contact your administrator to enable access."
                                ).classes("text-body2 text-center")

                        with ui.row().classes("w-full gap-3 justify-center").style(
                            "margin-top: 30px;"
                        ):
                            ui.button(
                                "Try Again",
                                icon="refresh",
                                on_click=lambda: ui.navigate.to("/"),
                            ).props("flat color=white").classes("button-default-style")

                            ui.button(
                                "Logout",
                                icon="logout",
                                on_click=lambda: ui.navigate.to("/logout"),
                            ).props("flat color=black").classes("button-close")
                    else:
                        ui.button(
                            "Login with SSO",
                            icon="login",
                            on_click=lambda: ui.navigate.to(
                                settings.OIDC_APP_LOGIN_ROUTE
                            ),
                        ).props("flat color=white").classes(
                            "button-default-style"
                        ).style(
                            "width: 220px; height: 44px; margin-top: 30px;"
                        )


@ui.page("/logout")
def logout() -> None:
    """
    Logout page.
    """

    app.storage.user["token"] = None
    app.storage.user["refresh_token"] = None
    app.storage.user["encryption_password"] = None

    ui.navigate.to("/")


app.add_static_files(url_path="/static", local_directory="static/")
ui.run(
    title=f"{settings.TAB_TITLE}",
    storage_secret=settings.STORAGE_SECRET,
    session_middleware_kwargs={"https_only": settings.HTTPS_ONLY_COOKIES},
    host="0.0.0.0",
    port=8888,
    favicon=f"static/{settings.FAVICON}",
    reconnect_timeout=15,
    uvicorn_reload_includes="*.py, *.js, *.vue",
)
