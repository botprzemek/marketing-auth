from workers import WorkerEntrypoint
from app import create_app
from adapters import D1DB, KVStore
from repo import Repo
from cache import UserPermsCache

# Create FastAPI app instance
app = create_app()


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        import asgi
        # Wire D1 and KV from env once per worker instance
        env = self.env
        try:
            if getattr(app.state, "_wired_env", None) is None:
                d1_binding = getattr(env, "D1", None)
                kv_binding = getattr(env, "RBAC", None)
                if d1_binding is not None:
                    app.state.repo = Repo(D1DB(d1_binding))
                if kv_binding is not None:
                    app.state.cache = UserPermsCache(KVStore(kv_binding))
                app.state._wired_env = True
        except Exception:
            # Fallback to defaults if wiring fails
            pass
        return await asgi.fetch(app, request.js_object, self.env)
