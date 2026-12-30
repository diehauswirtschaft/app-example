from contextlib import asynccontextmanager
from os import environ
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, Form, HTTPException, Request, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from jinja2 import ChoiceLoader, Environment, FileSystemLoader, PackageLoader, select_autoescape

from app_kit import brand_logo_svg, design_css, shell_asset, user_initials
from app_kit.auth import AuthError, AuthUnavailable, OIDC, OIDCSettings
from app_kit.directory import DirectoryClient, DirectoryError, DirectoryRejected
from app_kit.header_navigation import header_navigation
from sessions import open_store, required


APP_TITLE = "FastAPI-Beispiel"
TABS = (
    {"href": "/", "label": "Übersicht"},
    {"href": "/projekte", "label": "Projekte"},
    {"href": "/berichte", "label": "Berichte"},
)
AVATAR_LINKS = (
    {"href": "/profil", "label": "Mein Profil"},
    {"href": "/hilfe", "label": "Hilfe"},
)
PAGE_TITLES = {item["href"]: item["label"] for item in (*TABS, *AVATAR_LINKS)}
PAGE_TITLES.update({"/geschuetzt": "Geschützter Bereich", "/suche": "Suche"})


def local_auth():
    mode = required("APP_MODE")
    directory_mode = environ.get("APP_DIRECTORY_MODE", "off")
    if directory_mode not in ("off", "groups"):
        raise ValueError("APP_DIRECTORY_MODE muss off oder groups sein")
    if directory_mode == "groups" and mode != "sso":
        raise ValueError("APP_DIRECTORY_MODE=groups erfordert APP_MODE=sso")
    if mode == "preview":
        return None, None, None, None
    if mode != "sso":
        raise ValueError("APP_MODE muss preview oder sso sein")
    directory_origin = required("MEMBER_API_ORIGIN") if directory_mode == "groups" else None
    client_id = required("OIDC_CLIENT_ID")
    action_role = required("APP_PROTECTED_ROLE")
    settings = OIDCSettings(
        issuer=required("OIDC_ISSUER"), client_id=client_id, audience=client_id,
        origin=required("APP_ORIGIN"),
        client_secret_file=Path(required("OIDC_CLIENT_SECRET_FILE")),
        session_key_file=Path(required("OIDC_SESSION_KEY_FILE")),
        admission_roles=frozenset([required("OIDC_ADMISSION_ROLE")]),
        # AP-09: only the server selects the grant. OIDC limits extra audiences and lifetime.
        exchange_targets=frozenset({("dhw-member-api", "directory:read")}) if directory_origin else frozenset(),
    )
    store, engine = open_store()
    auth = OIDC(settings, store=store)
    directory = None
    if directory_origin:
        try:
            directory = DirectoryClient(auth, origin=directory_origin)
        except ValueError:
            raise ValueError("MEMBER_API_ORIGIN muss eine feste HTTPS-Origin sein") from None
    return auth, engine, action_role, directory


auth, engine, protected_role, directory = local_auth()


@asynccontextmanager
async def lifespan(_app):
    try:
        yield
    finally:
        if engine is not None:
            await engine.dispose()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_exception_handler(AuthError, lambda _request, _error: Response("Anmeldung fehlgeschlagen", 403))
app.add_exception_handler(AuthUnavailable, lambda _request, _error: Response("Anmeldung derzeit nicht verfügbar", 503))
views = Environment(
    loader=ChoiceLoader([
        FileSystemLoader(Path(__file__).parent / "templates"), PackageLoader("app_kit", "templates")
    ]),
    autoescape=select_autoescape(),
)
views.globals["user_initials"] = user_initials
assets = {"app-kit.css": (design_css(), "text/css")}
for signet in (False, True):
    for dark in (False, True):
        name = ("signet" if signet else "logo") + ("-dark" if dark else "") + ".svg"
        assets[name] = (brand_logo_svg(dark=dark, signet=signet), "image/svg+xml")
for name in ("shell.js", "navigation.js"):
    assets[name] = (shell_asset(name), "text/javascript")


@app.get("/assets/app-kit/{name}")
async def asset(name: str):
    if name not in assets:
        raise HTTPException(404)
    content, mime = assets[name]
    return Response(content, media_type=mime)


async def read_group_summary(request: Request) -> str:
    try:
        groups = await directory.groups(request, request_id=str(uuid4()))
        return f"Anzahl der Gremien: {len(groups)}."
    except DirectoryRejected as error:
        # AP-09: a malformed request or missing route is not a role denial.
        if error.status in (401, 403):
            return "Kein Zugriff auf den Gremienkatalog."
        return "Gremienzahl derzeit nicht verfügbar."
    except (DirectoryError, AuthError):
        return "Gremienzahl derzeit nicht verfügbar."


@app.get("/", response_class=HTMLResponse)
@app.get("/{section}", response_class=HTMLResponse)
async def page(request: Request):
    pathname = "/" + request.path_params.get("section", "")
    if pathname not in PAGE_TITLES:
        raise HTTPException(404)
    user = await auth.authenticate(request) if auth is not None else None
    protected = pathname == "/geschuetzt"
    group_summary = None
    if protected:
        if auth is None:
            raise HTTPException(404)
        if user is None:
            return RedirectResponse("/auth/login?bereich=geschuetzt", status_code=303, headers={"Cache-Control": "no-store"})
        check_protected_role(user)
        # AP-01/AP-09: use the authenticated request only after authorization; never render the list.
        if directory is not None and request.method == "GET":
            group_summary = await read_group_summary(request)
    query = request.query_params.get("q", "").strip() if pathname == "/suche" else None
    # The demo only searches the public navigation tabs, never protected content.
    results = [tab for tab in TABS if query.casefold() in tab["label"].casefold()] if query else []
    return HTMLResponse(views.get_template("index.html").render(
        query=query, results=results, app_title=APP_TITLE, page_title=APP_TITLE if pathname == "/" else PAGE_TITLES[pathname],
        user=user, csrf=request.state.csrf if user else "", sso_enabled=auth is not None,
        demo_user={"name": "Demo Person"} if auth is None else None,
        overview_active=pathname == "/", protected=protected, group_summary=group_summary,
        header_nav=header_navigation(
            "start", APP_TITLE, pathname, module_nav=TABS, avatar_links=AVATAR_LINKS,
        ),
    ), headers={"Cache-Control": "no-store"})


def check_protected_role(user):
    # AP-01: admission to sign in does not grant permission to this route.
    if protected_role not in user.roles:
        raise HTTPException(403)


@app.post("/geschuetzt")
async def protected_action(request: Request, csrf: str = Form(alias="_csrf")):
    if auth is None:
        raise HTTPException(404)
    user = await auth.authenticate(request)
    if user is None:
        raise HTTPException(401)
    check_protected_role(user)
    auth.require_csrf(request, csrf)
    return Response("Geschützte Aktion bestätigt.", media_type="text/plain", headers={"Cache-Control": "no-store"})


@app.get("/auth/login")
async def login(request: Request):
    if auth is None:
        raise HTTPException(404)
    # AP-01: select a known page, never forward an arbitrary URL. The page
    # checks the role again after the successful login.
    target = "/geschuetzt" if request.query_params.get("bereich") == "geschuetzt" else "/"
    return await auth.login(request, return_to=target)


@app.get("/auth/callback")
async def callback(request: Request):
    if auth is None:
        raise HTTPException(404)
    return await auth.callback(request)


@app.post("/auth/logout")
async def logout(request: Request, csrf: str = Form(alias="_csrf")):
    if auth is None:
        raise HTTPException(404)
    if await auth.authenticate(request) is None:
        raise HTTPException(401)
    cleared = await auth.logout(request, csrf)
    return RedirectResponse("/", status_code=303, headers={"Set-Cookie": cleared.headers["set-cookie"]})
