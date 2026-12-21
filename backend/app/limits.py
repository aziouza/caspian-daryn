"""Bound HTTP bodies before FastAPI/Starlette parses JSON or multipart data."""
from starlette.responses import JSONResponse

MAX_UPLOAD = 5 * 1024 * 1024
MAX_IMPORT_BODY = MAX_UPLOAD + 64 * 1024
MAX_JSON_BODY = 16 * 1024

class BoundedBodyMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http' or scope['method'] != 'POST':
            return await self.app(scope, receive, send)
        limit = MAX_IMPORT_BODY if scope['path'] == '/api/certificates/import' else MAX_JSON_BODY
        declared = [value for name, value in scope['headers'] if name == b'content-length']
        if declared:
            try:
                if len(declared) != 1 or not declared[0].isdigit():
                    raise ValueError()
                if int(declared[0]) > limit:
                    return await JSONResponse({'detail':'Request too large'},status_code=413)(scope,receive,send)
            except ValueError:
                return await JSONResponse({'detail':'Invalid content length'},status_code=400)(scope,receive,send)
        body = bytearray()
        while True:
            message = await receive()
            if message['type'] == 'http.disconnect':
                return
            chunk = message.get('body', b'')
            if len(body) + len(chunk) > limit:
                return await JSONResponse({'detail':'Request too large'},status_code=413)(scope,receive,send)
            body.extend(chunk)
            if not message.get('more_body', False):
                break
        done = False
        async def replay():
            nonlocal done
            if not done:
                done = True
                return {'type':'http.request','body':bytes(body),'more_body':False}
            return await receive()
        await self.app(scope, replay, send)
