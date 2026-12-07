from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, Request, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from jinja2 import ChoiceLoader, Environment, FileSystemLoader, PackageLoader, select_autoescape

from app_kit import brand_logo_svg, design_css, shell_asset, user_initials
from app_kit.auth import AuthError, AuthUnavailable, OIDC, OIDCSettings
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
    if mode == "preview":
        return None, None, None
    if mode != "sso":
        raise ValueError("APP_MODE muss preview oder sso sein")
    client_id = required("OIDC_CLIENT_ID")
    action_role = required("APP_PROTECTED_ROLE")
    settings = OIDCSettings(
        issuer=required("OIDC_ISSUER"), client_id=client_id, audience=client_id,
        origin=required("APP_ORIGIN"),
        client_secret_file=Path(required("OIDC_CLIENT_SECRET_FILE")),
        session_key_file=Path(required("OIDC_SESSION_KEY_FILE")),
        admission_roles=frozenset([required("OIDC_ADMISSION_ROLE")]),
    )
    store, engine = open_store()
    return OIDC(settings, store=store), engine, action_role


auth, engine, protected_role = local_auth()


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


@app.get("/", response_class=HTMLResponse)
@app.get("/{section}", response_class=HTMLResponse)
async def page(request: Request):
    pathname = "/" + request.path_params.get("section", "")
    if pathname not in PAGE_TITLES:
        raise HTTPException(404)
    user = await auth.authenticate(request) if auth is not None else None
    protected = pathname == "/geschuetzt"
    if protected:
        if auth is None:
            raise HTTPException(404)
        if user is None:
            return RedirectResponse("/auth/login", status_code=303, headers={"Cache-Control": "no-store"})
        check_protected_role(user)
    query = request.query_params.get("q", "").strip() if pathname == "/suche" else None
    # The demo only searches the public navigation tabs, never protected content.
    results = [tab for tab in TABS if query.casefold() in tab["label"].casefold()] if query else []
    return HTMLResponse(views.get_template("index.html").render(
        query=query, results=results, app_title=APP_TITLE, page_title=APP_TITLE if pathname == "/" else PAGE_TITLES[pathname],
        user=user, csrf=request.state.csrf if user else "", sso_enabled=auth is not None,
        demo_user={"name": "Demo Person"} if auth is None else None,
        overview_active=pathname == "/", protected=protected,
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
    return await auth.login(request)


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
