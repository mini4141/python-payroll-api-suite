"""GraphQL BFF for the Next.js app: JWT auth, Redis cache and rate limit, REST login for scripts."""

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from strawberry.fastapi import GraphQLRouter

from bff import clients
from bff.schema import Context, schema
from common import auth
from common.config import settings
from common.health import router as health
from common.logs import setup

logger = setup("bff")


def client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for")
    return fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "unknown")


async def get_context(request: Request) -> Context:
    return Context(token=request.headers.get("authorization"), client_ip=client_ip(request))


app = FastAPI(title="bff", version="1.0.0", description="GraphQL BFF (Strawberry) for the web app.")
app.include_router(health)
app.include_router(GraphQLRouter(schema, context_getter=get_context, graphql_ide="graphiql"), prefix="/graphql")


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    if request.url.path.startswith("/graphql") and request.method == "POST":
        if not await clients.allow("api", client_ip(request), settings().api_limit_per_minute):
            return JSONResponse({"detail": "rate limit exceeded"}, status_code=429)
    return await call_next(request)


class LoginIn(BaseModel):
    username: str
    password: str


@app.post("/auth/login", tags=["auth"])
async def login(body: LoginIn, request: Request) -> dict:
    cfg = settings()
    if not await clients.allow("login", client_ip(request), cfg.login_limit_per_minute):
        raise HTTPException(429, "too many login attempts, try again in a minute")
    if body.username != cfg.demo_user or body.password != cfg.demo_password:
        raise HTTPException(401, "invalid credentials")
    return {"access_token": auth.issue(body.username), "token_type": "bearer"}
