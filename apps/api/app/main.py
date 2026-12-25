from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from .database import Base, engine
from .routes import eval as eval_routes, commerce as commerce_routes
from .auth import decode_access_token
from .mcp_server import mcp, current_user_id

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Twiggy Commerce API & MCP Server", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def mcp_auth_middleware(request: Request, call_next):
    if request.url.path.startswith("/mcp"):
        auth_header = request.headers.get("authorization", "")
        if not auth_header.lower().startswith("bearer "):
            return JSONResponse({"error": "Missing Authorization: Bearer <token>"}, status_code=401)
        token = auth_header.split(" ", 1)[1].strip()
        try:
            user_id = decode_access_token(token)
        except Exception:
            return JSONResponse({"error": "Invalid or expired token"}, status_code=401)
        ctx_token = current_user_id.set(user_id)
        try:
            return await call_next(request)
        finally:
            current_user_id.reset(ctx_token)
    return await call_next(request)

@app.get("/health")
def health():
    return {"status": "ok", "service": "twiggy-api"}

app.include_router(eval_routes.router)
app.include_router(commerce_routes.router)
app.mount("/mcp", mcp.streamable_http_app())
