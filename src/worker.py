import jinja2
from fastapi import FastAPI, Request
from workers import WorkerEntrypoint

environment = jinja2.Environment()
template = environment.from_string("Hello, {{ name }}!")

app = FastAPI()


@app.get("/")
async def root():
    query = """
    SELECT quote, author
    FROM qtable
    ORDER BY RANDOM()
    LIMIT 1;
    """

    results = await self.env.D1.prepare(query).all()
    data = results.results

    return {data}


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        import asgi

        return await asgi.fetch(app, request.js_object, self.env)
