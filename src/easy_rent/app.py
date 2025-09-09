import sentry_sdk
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
from sentry_sdk.integrations.starlette import StarletteIntegration
from starlette.responses import Response
from starlette.status import HTTP_200_OK

import constant
from account.agent_router import router as agent_router
from account.router import router as account_router
from easy_rent import logging
from owner.router import router as owner_router
from renter.router import router as renter_router

if constant.SENTRY_DNS:
    sentry_sdk.init(
        dsn=constant.SENTRY_DNS,
        environment=constant.SENTRY_ENVIRONMENT,
        release=constant.VERSION,
        integrations=[
            SqlalchemyIntegration(),
            StarletteIntegration(),
            FastApiIntegration(),
        ],
    )

app = FastAPI(
    debug=True,
)

origins = ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(account_router, prefix="/api/v1/user", tags=["Users"])
app.include_router(agent_router, prefix="/api/v1/agent", tags=["Agent"])
app.include_router(renter_router, prefix="/api/v1/renter", tags=["Renter"])
app.include_router(owner_router, prefix="/api/v1/owner", tags=["Owner"])


@app.on_event("startup")
async def startup():  # pragma: no cover
    logging.init()


@app.get("/health")
def health() -> Response:
    return Response(
        status_code=HTTP_200_OK,
        content='{"status": "healthy", "message": "Service is running"}',
        media_type="application/json",
    )
