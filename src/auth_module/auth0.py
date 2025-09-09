import warnings

import constant
from auth_module import jwkslib

with warnings.catch_warnings():
    warnings.filterwarnings("ignore", category=DeprecationWarning)
    from jose import jwt

import logging

logger = logging.getLogger(__name__)


class AuthError(Exception):
    error: dict
    status_code: int

    def __init__(self, error: dict, status_code: int):
        self.error = error
        self.status_code = status_code

    def __repr__(self):
        return f"<AuthError '{self.error}' {self.status_code}>"


async def get_auth_payload(token):
    print(f"Raw token: {token[:100]}...")  # First 100 chars
    print(f"Token length: {len(token)}")
    
    try:
        unverified_header = jwt.get_unverified_header(token)
        print(f"Token header: {unverified_header}")
        print(f"Token type: {'JWE' if 'enc' in unverified_header else 'JWS'}")
        print(f"Looking for KID: {unverified_header.get('kid')}")
        
        # Check if this is an encrypted token (JWE)
        if 'enc' in unverified_header:
            print("ERROR: This is an encrypted JWT (JWE), not a signed JWT (JWS)")
            print("Auth0 should be configured to return signed JWTs, not encrypted ones")
            raise AuthError(
                {"code": "invalid_token_type", "description": "Encrypted tokens are not supported. Please use signed tokens."},
                401,
            )
        
        if 'kid' not in unverified_header:
            print("ERROR: No 'kid' field found in token header")
            raise AuthError(
                {"code": "invalid_header", "description": "Token missing 'kid' field"},
                401,
            )
        
        jwks_key = await jwkslib.get(unverified_header["kid"])
        if not jwks_key:
            print(f"JWKS key not found for KID: {unverified_header['kid']}")
            raise AuthError(
                {"code": "invalid_header", "description": "Unable to find appropriate key"},
                401,
            )
        
        print(f"Found JWKS key: {jwks_key}")
    except KeyError as e:
        print(f"KeyError in token processing: {e}")
        raise AuthError(
            {"code": "invalid_header", "description": f"Token missing required field: {e}"},
            401,
        )

    try:
        # Decode without validation first to see the claims
        unverified_payload = jwt.get_unverified_claims(token)
        print(f"Token claims: {unverified_payload}")
        print(f"Expected audience: {constant.AUTH0_API_AUDIENCE}")
        print(f"Expected issuer: https://{constant.AUTH0_DOMAIN}/")
        print(f"Token audience: {unverified_payload.get('aud')}")
        print(f"Token issuer: {unverified_payload.get('iss')}")
        
        payload = jwt.decode(
            token,
            jwks_key,
            algorithms=constant.AUTH0_ALGORITHMS,
            audience=constant.AUTH0_API_AUDIENCE,
            issuer=f"https://{constant.AUTH0_DOMAIN}/",
        )
    except jwt.ExpiredSignatureError:
        raise AuthError(
            {"code": "token_expired", "description": "token is expired"}, 401
        )
    except jwt.JWTClaimsError:
        raise AuthError(
            {
                "code": "invalid_claims",
                "description": "incorrect claims,"
                "please check the audience and issuer",
            },
            401,
        )
    except Exception:
        raise AuthError(
            {
                "code": "invalid_header",
                "description": "Unable to parse authentication" " token.",
            },
            401,
        )
    return {k: v for k, v in payload.items()}
