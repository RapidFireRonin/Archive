from starlette.applications import Starlette
from starlette.responses import PlainTextResponse
import uvicorn

app = Starlette()

@app.route("/")
async def homepage(request):
    return PlainTextResponse("Starlette is working!")

if __name__ == "__main__":
    uvicorn.run(app, port=8000)